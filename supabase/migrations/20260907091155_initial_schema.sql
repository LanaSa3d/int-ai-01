create extension if not exists vector with schema extensions;

-- The reusable engine supports multiple APTWatch platform configurations.
create table public.platforms (
    id text primary key,
    display_name text not null,
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    constraint platform_id_format check (id ~ '^[a-z][a-z0-9_-]*$')
);

-- A tenant represents one customer or isolated demonstration environment.
create table public.tenants (
    id uuid primary key default gen_random_uuid(),
    name text not null,
    created_at timestamptz not null default now()
);

-- Prototype roles are data rather than hard-coded Python values.
create table public.roles (
    id text primary key,
    display_name text not null
);

-- Trusted access context comes from this table after Supabase verifies the user.
create table public.platform_memberships (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    platform_id text not null references public.platforms(id),
    tenant_id uuid not null references public.tenants(id) on delete cascade,
    role_id text not null references public.roles(id),
    is_active boolean not null default true,
    created_at timestamptz not null default now(),
    unique (user_id, platform_id, tenant_id, role_id)
);

-- scope_type makes shared documents explicit instead of relying only on a null tenant.
create table public.documents (
    id uuid primary key default gen_random_uuid(),
    platform_id text not null references public.platforms(id),
    tenant_id uuid references public.tenants(id) on delete cascade,
    scope_type text not null default 'tenant',
    title text not null,
    module text,
    allowed_roles text[] not null,
    created_by uuid references auth.users(id) on delete set null,
    created_at timestamptz not null default now(),
    constraint document_scope_is_valid check (
        (scope_type = 'tenant' and tenant_id is not null)
        or (scope_type = 'shared' and tenant_id is null)
    ),
    constraint document_roles_are_present check (cardinality(allowed_roles) > 0)
);

-- Replacing a file creates a new version instead of silently changing old evidence.
create table public.document_versions (
    id uuid primary key default gen_random_uuid(),
    document_id uuid not null references public.documents(id) on delete cascade,
    version_label text not null,
    language text not null,
    file_type text not null,
    storage_path text not null,
    approval_status text not null default 'draft',
    checksum text,
    created_at timestamptz not null default now(),
    unique (document_id, version_label),
    constraint document_language_is_supported check (language in ('ar', 'en')),
    constraint document_file_type_is_supported check (
        file_type in ('pdf', 'docx', 'txt', 'md')
    ),
    constraint document_approval_status_is_valid check (
        approval_status in ('draft', 'approved', 'retired')
    )
);

-- One chunk is a searchable piece of a document and carries its citation fields.
create table public.document_chunks (
    id uuid primary key default gen_random_uuid(),
    document_version_id uuid not null references public.document_versions(id) on delete cascade,
    chunk_index integer not null,
    content text not null,
    page_number integer not null,
    section text not null,
    language text not null,
    embedding extensions.vector(1024),
    created_at timestamptz not null default now(),
    unique (document_version_id, chunk_index),
    constraint chunk_index_is_valid check (chunk_index >= 0),
    constraint chunk_page_is_valid check (page_number >= 1),
    constraint chunk_language_is_supported check (language in ('ar', 'en'))
);

create index memberships_by_user
    on public.platform_memberships (user_id, platform_id, tenant_id)
    where is_active;

create index documents_by_scope
    on public.documents (platform_id, tenant_id, module);

create index chunks_by_version
    on public.document_chunks (document_version_id);

-- Row Level Security is enabled immediately, before application data is added.
alter table public.platforms enable row level security;
alter table public.tenants enable row level security;
alter table public.roles enable row level security;
alter table public.platform_memberships enable row level security;
alter table public.documents enable row level security;
alter table public.document_versions enable row level security;
alter table public.document_chunks enable row level security;

create policy "authenticated users can read active platforms"
on public.platforms for select to authenticated
using (is_active);

create policy "authenticated users can read role names"
on public.roles for select to authenticated
using (true);

create policy "users can read their own memberships"
on public.platform_memberships for select to authenticated
using (user_id = auth.uid() and is_active);

create policy "users can read their own tenants"
on public.tenants for select to authenticated
using (
    exists (
        select 1
        from public.platform_memberships membership
        where membership.tenant_id = tenants.id
          and membership.user_id = auth.uid()
          and membership.is_active
    )
);

create policy "users can read authorized documents"
on public.documents for select to authenticated
using (
    exists (
        select 1
        from public.platform_memberships membership
        where membership.user_id = auth.uid()
          and membership.platform_id = documents.platform_id
          and membership.is_active
          and membership.role_id = any (documents.allowed_roles)
          and (
              documents.scope_type = 'shared'
              or membership.tenant_id = documents.tenant_id
          )
    )
);

create policy "users can read approved document versions"
on public.document_versions for select to authenticated
using (
    approval_status = 'approved'
    and exists (
        select 1
        from public.documents document
        where document.id = document_versions.document_id
    )
);

create policy "users can read chunks from approved documents"
on public.document_chunks for select to authenticated
using (
    exists (
        select 1
        from public.document_versions document_version
        where document_version.id = document_chunks.document_version_id
          and document_version.approval_status = 'approved'
    )
);
