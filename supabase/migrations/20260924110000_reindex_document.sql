-- Replace a document version's chunks in one transaction during re-indexing.
create or replace function public.replace_document_version_chunks(
    p_version_id uuid,
    p_language text,
    p_chunks jsonb
)
returns integer
language plpgsql
security definer
set search_path = public
as $$
begin
    delete from public.document_chunks
    where document_version_id = p_version_id;

    insert into public.document_chunks (
        document_version_id,
        chunk_index,
        content,
        page_number,
        section,
        language,
        embedding
    )
    select
        p_version_id,
        (chunk ->> 'chunk_index')::integer,
        chunk ->> 'content',
        (chunk ->> 'page_number')::integer,
        chunk ->> 'section',
        p_language,
        (chunk -> 'embedding')::text::extensions.vector
    from jsonb_array_elements(p_chunks) as chunk;

    update public.document_versions
    set approval_status = 'approved'
    where id = p_version_id;

    return jsonb_array_length(p_chunks);
end;
$$;

revoke all on function public.replace_document_version_chunks(uuid, text, jsonb)
from public, anon, authenticated;

grant execute on function public.replace_document_version_chunks(uuid, text, jsonb)
to service_role;
