-- S4 migration: FR-PROF-02 (S4-02, D-82). An OJT or a facilitator changes the own contact number offline.
--
-- 1. private.push_profile: sync_push entity `profiles`, op_type `update` only. The own row only.
--    The payload has only `contact_no` (text or null). An empty text clears the number.
--    The column check `^[0-9+() -]{0,20}$` stays. A bad value gives the cause `invalid_data`.
--    Last write wins (offline sync design, section 7): the server does not compare `base_version`.
--    The audit trigger of `profiles` records the change (FR-AUD-01).
-- 2. private.current_record and public.sync_push: the same as in 20261030120000_s3_reports_corrections,
--    with the entity `profiles` added.

-- ---------------------------------------------------------------------------
-- 1. Profiles: the own contact number (FR-PROF-02)
-- ---------------------------------------------------------------------------
create function private.push_profile(p_op jsonb, p_uid uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  v_p jsonb := p_op -> 'payload';
  v_id uuid := (p_op ->> 'entity_id')::uuid;
  v_contact text;
  v_row public.profiles;
begin
  if p_op ->> 'op_type' is distinct from 'update' then
    perform private.reject('unsupported');
  end if;
  if v_id is distinct from p_uid then
    perform private.reject('forbidden');
  end if;
  -- Only the contact number can change. Each other key (role, full_name, status) is refused.
  if jsonb_typeof(v_p) is distinct from 'object' or not (v_p ? 'contact_no')
     or exists (select 1 from jsonb_object_keys(v_p) k where k <> 'contact_no')
     or jsonb_typeof(v_p -> 'contact_no') not in ('string', 'null') then
    perform private.reject('invalid_data');
  end if;
  v_contact := nullif(btrim(v_p ->> 'contact_no'), '');

  select * into v_row from public.profiles where id = p_uid for update;
  if v_row.id is null then
    perform private.reject('not_found');
  end if;
  if v_row.contact_no is distinct from v_contact then
    update public.profiles set contact_no = v_contact where id = p_uid returning * into v_row;
  end if;
  return to_jsonb(v_row) - 'change_seq';
end $$;

revoke all on function private.push_profile(jsonb, uuid) from public;

-- ---------------------------------------------------------------------------
-- 2. current_record and sync_push with the entity `profiles`
-- ---------------------------------------------------------------------------
create or replace function private.current_record(p_entity text, p_id uuid) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare
  v jsonb;
begin
  if p_entity = 'punches' then
    select to_jsonb(t) - 'change_seq' into v from public.punches t
    where t.id = p_id and private.can_read_ojt(t.ojt_id);
  elsif p_entity = 'weekly_reports' then
    select to_jsonb(t) - 'change_seq' into v from public.weekly_reports t
    where t.id = p_id and private.can_read_ojt(t.ojt_id);
  elsif p_entity = 'attachments' then
    select to_jsonb(t) - 'change_seq' into v from public.attachments t
    where t.id = p_id and private.can_read_ojt(t.owner_id);
  elsif p_entity = 'correction_requests' then
    select to_jsonb(t) - 'change_seq' into v from public.correction_requests t
    where t.id = p_id and private.can_read_ojt(t.ojt_id);
  elsif p_entity = 'report_events' then
    select to_jsonb(t) - 'change_seq' into v from public.report_events t
    where t.id = p_id and private.can_read_report(t.report_id);
  elsif p_entity = 'notifications' then
    select to_jsonb(t) - 'change_seq' into v from public.notifications t
    where t.id = p_id and t.user_id = (select auth.uid());
  elsif p_entity = 'profiles' then
    select to_jsonb(t) - 'change_seq' into v from public.profiles t
    where t.id = p_id and t.id = (select auth.uid());
  end if;
  return v;
end $$;

create or replace function public.sync_push(p_ops jsonb, p_device_now timestamptz default null) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  v_uid uuid := (select auth.uid());
  v_offset_now int;
  v_op jsonb;
  v_op_id uuid;
  v_record jsonb;
  v_results jsonb := '[]'::jsonb;
  v_constraint text;
  v_result jsonb;
begin
  if (select private.my_role()) is null or (select private.my_role()) not in ('ojt', 'facilitator') then
    raise exception 'sync is for active OJT and facilitator accounts' using errcode = '42501';
  end if;
  if jsonb_typeof(p_ops) is distinct from 'array' then
    raise exception 'p_ops must be an array of 1 to 50 operations' using errcode = '22023';
  end if;
  if jsonb_array_length(p_ops) not between 1 and 50 then
    raise exception 'p_ops must be an array of 1 to 50 operations' using errcode = '22023';
  end if;
  if p_device_now is not null then
    v_offset_now := round(extract(epoch from (now() - p_device_now)));
  end if;

  for v_op in select value from jsonb_array_elements(p_ops) loop
    v_record := null;
    begin
      v_op_id := (v_op ->> 'op_id')::uuid;
      if v_op_id is null then
        perform private.reject('invalid_data');
      end if;
      if exists (select 1 from public.processed_ops where op_id = v_op_id) then
        raise exception 'duplicate' using errcode = 'PSDUP';
      end if;
      v_record := case v_op ->> 'entity'
        when 'punches' then private.push_punch(v_op, v_uid, v_offset_now)
        when 'weekly_reports' then private.push_report(v_op, v_uid)
        when 'attachments' then private.push_attachment(v_op, v_uid)
        when 'report_events' then private.push_report_event(v_op, v_uid)
        when 'correction_requests' then private.push_correction(v_op, v_uid)
        when 'notifications' then private.push_notification(v_op, v_uid)
        when 'profiles' then private.push_profile(v_op, v_uid)
      end;
      if v_record is null then
        perform private.reject('unsupported');
      end if;
      insert into public.processed_ops (op_id, user_id, result) values (v_op_id, v_uid, 'applied');
      v_result := jsonb_build_object('result', 'applied', 'record', v_record);
    exception
      when sqlstate 'PSDUP' then
        v_result := jsonb_build_object('result', 'duplicate');
      when sqlstate 'PSCON' then
        v_result := jsonb_build_object('result', 'conflict', 'cause', 'version');
      when sqlstate 'PSDEC' then
        v_result := jsonb_build_object('result', 'conflict', 'cause', 'decided');
      when sqlstate 'PSREJ' then
        v_result := jsonb_build_object('result', 'rejected', 'cause', sqlerrm);
      when unique_violation then
        get stacked diagnostics v_constraint = constraint_name;
        if v_constraint = 'weekly_reports_ojt_id_week_start_key' then
          v_result := jsonb_build_object('result', 'conflict', 'cause', 'week_exists');
        else
          v_result := jsonb_build_object('result', 'duplicate');
        end if;
      when foreign_key_violation then
        v_result := jsonb_build_object('result', 'rejected', 'cause', 'invalid_reference');
      when check_violation or not_null_violation or invalid_text_representation
        or invalid_datetime_format or datetime_field_overflow or numeric_value_out_of_range
        or string_data_right_truncation or invalid_parameter_value then
        v_result := jsonb_build_object('result', 'rejected', 'cause', 'invalid_data');
    end;
    if v_result ->> 'result' in ('duplicate', 'conflict') then
      begin
        v_result := v_result || jsonb_build_object('record',
          private.current_record(v_op ->> 'entity', (v_op ->> 'entity_id')::uuid));
      exception when invalid_text_representation then
        null;
      end;
    end if;
    v_results := v_results || jsonb_build_array(jsonb_build_object('op_id', v_op ->> 'op_id') || v_result);
  end loop;

  return jsonb_build_object('server_time', now(), 'results', v_results);
end $$;
