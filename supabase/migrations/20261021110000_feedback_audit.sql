create table public.feedback (
    id uuid primary key default gen_random_uuid(),
    message_id uuid not null unique references public.messages(id) on delete cascade,
    user_id uuid not null references auth.users(id) on delete cascade,
    rating smallint not null check (rating in (-1, 1)),
    comment text check (char_length(comment) <= 500),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table public.audit_events (
    id bigint generated always as identity primary key,
    actor_user_id uuid references auth.users(id) on delete set null,
    platform_id text not null references public.platforms(id),
    tenant_id uuid not null references public.tenants(id) on delete cascade,
    event_type text not null check (event_type in ('answer', 'feedback')),
    result text not null check (result in ('answered', 'fallback', 'recorded')),
    conversation_id uuid references public.conversations(id) on delete set null,
    duration_ms integer check (duration_ms is null or duration_ms >= 0),
    created_at timestamptz not null default now()
);

create index audit_events_by_scope on public.audit_events
    (platform_id, tenant_id, created_at desc);

alter table public.feedback enable row level security;
alter table public.audit_events enable row level security;

create policy "users read their own scoped feedback"
on public.feedback for select to authenticated
using (
    user_id = auth.uid()
    and exists (
        select 1 from public.messages message
        where message.id = feedback.message_id and message.role = 'assistant'
    )
);

create policy "active platform admins read scoped audit events"
on public.audit_events for select to authenticated
using (
    exists (
        select 1 from public.platform_memberships membership
        where membership.user_id = auth.uid()
          and membership.platform_id = audit_events.platform_id
          and membership.tenant_id = audit_events.tenant_id
          and membership.role_id = 'platform_admin'
          and membership.is_active
    )
);

-- Only server credentials may write. Even those credentials cannot rewrite history.
create function public.prevent_audit_mutation()
returns trigger language plpgsql set search_path = public as $$
begin
    raise exception 'Audit events are append-only';
end;
$$;

create trigger audit_events_append_only before update or delete on public.audit_events
for each row execute function public.prevent_audit_mutation();
