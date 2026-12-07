-- Run only in a disposable Supabase-compatible test database after the migration.
-- Requires an administrative test connection able to SET ROLE. No real data.
begin;

set local role authenticated;
select set_config('request.jwt.claims',
    '{"sub":"aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa","role":"authenticated"}', true);
insert into public.dr_upload_ownership (upload_id)
values ('11111111-1111-4111-8111-111111111111');

do $$
begin
    if (select count(*) from public.dr_upload_ownership
        where upload_id = '11111111-1111-4111-8111-111111111111') <> 1 then
        raise exception 'owner cannot read own metadata';
    end if;
    begin
        update public.dr_upload_ownership
        set owner_id = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
        where upload_id = '11111111-1111-4111-8111-111111111111';
        raise exception 'ownership update was allowed';
    exception when insufficient_privilege then null;
    end;
end $$;

select set_config('request.jwt.claims',
    '{"sub":"bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb","role":"authenticated"}', true);
do $$
begin
    if (select count(*) from public.dr_upload_ownership
        where upload_id = '11111111-1111-4111-8111-111111111111') <> 0 then
        raise exception 'cross-user read was allowed';
    end if;
    begin
        insert into public.dr_upload_ownership (upload_id, owner_id)
        values ('22222222-2222-4222-8222-222222222222',
                'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa');
        raise exception 'cross-user insert was allowed';
    exception when insufficient_privilege then null;
    end;
end $$;

reset role;
set local role anon;
do $$
begin
    begin
        perform * from public.dr_upload_ownership;
        raise exception 'anonymous read was allowed';
    exception when insufficient_privilege then null;
    end;
end $$;

rollback;
