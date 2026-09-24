-- Search only chunks authorized for the signed-in user's active membership.
create or replace function public.search_authorized_chunks(
    p_platform_id text,
    p_tenant_id uuid,
    p_module text,
    p_query_embedding extensions.vector(1024),
    p_match_count integer
)
returns table (
    content text,
    document_name text,
    version_label text,
    page_number integer,
    section text,
    similarity double precision
)
language sql
stable
security invoker
set search_path = public, extensions
as $$
    select
        chunk.content,
        document.title as document_name,
        document_version.version_label,
        chunk.page_number,
        chunk.section,
        1 - (chunk.embedding <=> p_query_embedding) as similarity
    from public.document_chunks as chunk
    join public.document_versions as document_version
      on document_version.id = chunk.document_version_id
    join public.documents as document
      on document.id = document_version.document_id
    where chunk.embedding is not null
      and document_version.approval_status = 'approved'
      and document.platform_id = p_platform_id
      and (document.scope_type = 'shared' or document.tenant_id = p_tenant_id)
      and (p_module is null or document.module = p_module)
      and exists (
          select 1
          from public.platform_memberships as membership
          where membership.user_id = auth.uid()
            and membership.platform_id = p_platform_id
            and membership.tenant_id = p_tenant_id
            and membership.is_active
            and membership.role_id = any(document.allowed_roles)
      )
    order by chunk.embedding <=> p_query_embedding
    limit least(greatest(p_match_count, 1), 8);
$$;

revoke all on function public.search_authorized_chunks(
    text, uuid, text, extensions.vector, integer
) from public, anon;

grant execute on function public.search_authorized_chunks(
    text, uuid, text, extensions.vector, integer
) to authenticated;
