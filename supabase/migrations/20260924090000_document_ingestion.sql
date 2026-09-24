-- Uploaded source files stay private and are read only by the backend.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
    'approved-documents',
    'approved-documents',
    false,
    10485760,
    array['application/pdf']
)
on conflict (id) do update set
    public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

-- One backend call saves the document, version, and chunks in one database transaction.
create or replace function public.save_ingested_document(
    p_document_id uuid,
    p_version_id uuid,
    p_platform_id text,
    p_tenant_id uuid,
    p_title text,
    p_module text,
    p_allowed_roles text[],
    p_created_by uuid,
    p_version_label text,
    p_language text,
    p_storage_path text,
    p_chunks jsonb
)
returns table (document_id uuid, version_id uuid, chunk_count integer)
language plpgsql
security definer
set search_path = public
as $$
begin
    insert into public.documents (
        id,
        platform_id,
        tenant_id,
        scope_type,
        title,
        module,
        allowed_roles,
        created_by
    )
    values (
        p_document_id,
        p_platform_id,
        p_tenant_id,
        'tenant',
        p_title,
        nullif(p_module, ''),
        p_allowed_roles,
        p_created_by
    );

    insert into public.document_versions (
        id,
        document_id,
        version_label,
        language,
        file_type,
        storage_path,
        approval_status
    )
    values (
        p_version_id,
        p_document_id,
        p_version_label,
        p_language,
        'pdf',
        p_storage_path,
        'approved'
    );

    insert into public.document_chunks (
        document_version_id,
        chunk_index,
        content,
        page_number,
        section,
        language
    )
    select
        p_version_id,
        (chunk ->> 'chunk_index')::integer,
        chunk ->> 'content',
        (chunk ->> 'page_number')::integer,
        chunk ->> 'section',
        p_language
    from jsonb_array_elements(p_chunks) as chunk;

    return query
    select p_document_id, p_version_id, jsonb_array_length(p_chunks);
end;
$$;

revoke all on function public.save_ingested_document(
    uuid, uuid, text, uuid, text, text, text[], uuid, text, text, text, jsonb
) from public, anon, authenticated;

grant execute on function public.save_ingested_document(
    uuid, uuid, text, uuid, text, text, text[], uuid, text, text, text, jsonb
) to service_role;
