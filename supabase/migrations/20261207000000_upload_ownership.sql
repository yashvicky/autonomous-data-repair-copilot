-- Ownership metadata only. This migration does not store or secure CSV files.
-- Apply only to an isolated test project until security review is complete.
create table public.dr_upload_ownership (
    upload_id uuid primary key,
    owner_id uuid not null default auth.uid(),
    created_at timestamptz not null default now()
);

alter table public.dr_upload_ownership enable row level security;
alter table public.dr_upload_ownership force row level security;

revoke all on table public.dr_upload_ownership from public, anon, authenticated;
grant select, insert on table public.dr_upload_ownership to authenticated;

create policy dr_upload_owner_select on public.dr_upload_ownership
    for select to authenticated
    using ((select auth.uid()) = owner_id);

create policy dr_upload_owner_insert on public.dr_upload_ownership
    for insert to authenticated
    with check ((select auth.uid()) = owner_id);

-- No update or delete grant/policy: ownership cannot be reassigned by users.
-- Table owners, superusers, and bypassrls roles may still bypass RLS. Production
-- request paths must use a restricted role and independently enforce ownership.
