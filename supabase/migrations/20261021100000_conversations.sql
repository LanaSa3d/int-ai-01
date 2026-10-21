create table public.conversations (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    platform_id text not null references public.platforms(id),
    tenant_id uuid not null references public.tenants(id) on delete cascade,
    title text not null default 'New conversation',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    constraint conversation_title_length check (char_length(title) between 1 and 200)
);

create table public.messages (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null references public.conversations(id) on delete cascade,
    role text not null,
    content text not null,
    language text not null,
    fallback boolean,
    created_at timestamptz not null default now(),
    constraint message_role_valid check (role in ('user', 'assistant')),
    constraint message_language_valid check (language in ('ar', 'en')),
    constraint message_content_length check (char_length(content) between 1 and 20000),
    constraint message_fallback_valid check (
        (role = 'user' and fallback is null)
        or (role = 'assistant' and fallback is not null)
    )
);

create table public.citations (
    id uuid primary key default gen_random_uuid(),
    message_id uuid not null references public.messages(id) on delete cascade,
    document_name text not null,
    version text not null,
    page integer not null check (page >= 1),
    section text not null,
    created_at timestamptz not null default now()
);

create index conversations_by_owner_scope
    on public.conversations (user_id, platform_id, tenant_id, updated_at desc);
create index messages_by_conversation
    on public.messages (conversation_id, created_at, id);
create index citations_by_message on public.citations (message_id);

alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.citations enable row level security;

create policy "users read their scoped conversations"
on public.conversations for select to authenticated
using (
    user_id = auth.uid()
    and exists (
        select 1 from public.platform_memberships membership
        where membership.user_id = auth.uid()
          and membership.platform_id = conversations.platform_id
          and membership.tenant_id = conversations.tenant_id
          and membership.is_active
    )
);

create policy "users read messages in their scoped conversations"
on public.messages for select to authenticated
using (
    exists (
        select 1 from public.conversations conversation
        where conversation.id = messages.conversation_id
    )
);

create policy "users read citations in their scoped conversations"
on public.citations for select to authenticated
using (
    exists (
        select 1 from public.messages message
        where message.id = citations.message_id
    )
);

-- Only FastAPI's service credential can append a verified question/answer pair.
create function public.save_conversation_exchange(
    p_conversation_id uuid,
    p_user_id uuid,
    p_platform_id text,
    p_tenant_id uuid,
    p_question text,
    p_language text,
    p_answer text,
    p_fallback boolean,
    p_citations jsonb
)
returns void
language plpgsql
security definer
set search_path = public
as $$
declare
    v_answer_id uuid;
begin
    if not exists (
        select 1 from public.conversations conversation
        where conversation.id = p_conversation_id
          and conversation.user_id = p_user_id
          and conversation.platform_id = p_platform_id
          and conversation.tenant_id = p_tenant_id
        for update
    ) then
        raise exception 'Conversation not found in this user and workspace';
    end if;

    if p_fallback and jsonb_array_length(p_citations) > 0 then
        raise exception 'Fallback answers cannot have citations';
    end if;

    insert into public.messages (conversation_id, role, content, language)
    values (p_conversation_id, 'user', p_question, p_language);

    insert into public.messages (conversation_id, role, content, language, fallback)
    values (p_conversation_id, 'assistant', p_answer, p_language, p_fallback)
    returning id into v_answer_id;

    insert into public.citations (message_id, document_name, version, page, section)
    select
        v_answer_id,
        citation ->> 'document_name',
        citation ->> 'version',
        (citation ->> 'page')::integer,
        citation ->> 'section'
    from jsonb_array_elements(p_citations) citation;

    update public.conversations
    set title = case
            when title = 'New conversation' then left(p_question, 200)
            else title
        end,
        updated_at = now()
    where id = p_conversation_id;
end;
$$;

revoke all on function public.save_conversation_exchange(
    uuid, uuid, text, uuid, text, text, text, boolean, jsonb
) from public, anon, authenticated;
grant execute on function public.save_conversation_exchange(
    uuid, uuid, text, uuid, text, text, text, boolean, jsonb
) to service_role;
