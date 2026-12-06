-- FR-AUD-03, D-86: a one-way copy of each new audit entry to MongoDB Atlas, through the Edge Function mongo-mirror.
-- The copy is best effort. pg_net queues the HTTP call in this transaction and sends it after the commit,
-- in a background worker. Thus a slow or failed call does not stop or change the audited action.
-- No row in private.mirror_config = no copy (the default on each new database).

create extension if not exists pg_net with schema extensions;

-- One row: the function URL and the shared secret. Only the database owner can read it (private schema, no grants).
create table private.mirror_config (
  id int primary key default 1 check (id = 1),
  url text not null,
  secret text not null
);
revoke all on private.mirror_config from public, anon, authenticated;

create function private.mirror_audit() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
  v_url text;
  v_secret text;
begin
  select c.url, c.secret into v_url, v_secret from private.mirror_config c where c.id = 1;
  if v_url is null then
    return null;
  end if;
  begin
    perform net.http_post(
      url := v_url,
      body := to_jsonb(new),
      headers := jsonb_build_object('Content-Type', 'application/json', 'x-mirror-secret', v_secret),
      timeout_milliseconds := 5000
    );
  exception when others then
    -- The copy must never stop the audited action. A lost copy is acceptable (FR-AUD-03).
    null;
  end;
  return null;
end $$;

revoke all on function private.mirror_audit() from public, anon, authenticated;

create trigger mirror_to_mongo after insert on public.audit_logs
  for each row execute function private.mirror_audit();
