// L2 tests of the contact number change through sync_push (FR-PROF-02, S4-02, D-82). TC-ST-OJT-05 (server part).
// ojt4 and fac1 change their own contact number. The tests put the first value back at the end.
import { randomUUID } from 'node:crypto';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { SEED, signedIn } from './helpers';

interface PushResult {
  op_id: string;
  result: 'applied' | 'duplicate' | 'conflict' | 'rejected';
  cause?: string;
  record?: Record<string, unknown> | null;
}

function profileOp(entityId: string, payload: unknown, over: Record<string, unknown> = {}) {
  return { op_id: randomUUID(), entity: 'profiles', entity_id: entityId, op_type: 'update', payload, base_version: 1, ...over };
}

async function push(client: SupabaseClient, ops: unknown[]): Promise<PushResult[]> {
  const { data, error } = await client.rpc('sync_push', { p_ops: ops, p_device_now: new Date().toISOString() });
  if (error) {
    throw new Error(`sync_push failed: ${error.message}`);
  }
  return (data as { results: PushResult[] }).results;
}

async function contactOf(client: SupabaseClient, id: string): Promise<string | null> {
  const { data, error } = await client.from('profiles').select('contact_no').eq('id', id).single();
  if (error) {
    throw error;
  }
  return (data as { contact_no: string | null }).contact_no;
}

describe('TC-ST-OJT-05 (server part): own contact number through sync_push (FR-PROF-02)', () => {
  let ojt: SupabaseClient;
  let fac: SupabaseClient;
  let admin: SupabaseClient;
  let ojtFirst: string | null;
  let facFirst: string | null;

  beforeAll(async () => {
    [ojt, fac, admin] = await Promise.all([signedIn(SEED.ojt4.email), signedIn(SEED.fac1.email), signedIn(SEED.admin.email)]);
    ojtFirst = await contactOf(ojt, SEED.ojt4.id);
    facFirst = await contactOf(fac, SEED.fac1.id);
  });

  afterAll(async () => {
    await push(ojt, [profileOp(SEED.ojt4.id, { contact_no: ojtFirst })]);
    await push(fac, [profileOp(SEED.fac1.id, { contact_no: facFirst })]);
  });

  it('TC-ST-OJT-05: an OJT changes the own contact number; the record and an audit entry come back', async () => {
    const value = `0917 ${Math.floor(1000000 + Math.random() * 8999999)}`;
    const op = profileOp(SEED.ojt4.id, { contact_no: `  ${value} ` });
    const [result] = await push(ojt, [op]);
    expect(result).toMatchObject({ result: 'applied', record: { id: SEED.ojt4.id, contact_no: value } });
    expect(await contactOf(ojt, SEED.ojt4.id)).toBe(value);

    // FR-SYNC-05: the same op_id again is a duplicate with the server record.
    const [again] = await push(ojt, [op]);
    expect(again).toMatchObject({ result: 'duplicate', record: { id: SEED.ojt4.id, contact_no: value } });

    // FR-AUD-01: the audit trigger of profiles records the change with the OJT as the actor.
    const { data: audit, error } = await admin
      .from('audit_logs')
      .select('actor_id, action, after_data')
      .eq('entity', 'profiles')
      .eq('entity_id', SEED.ojt4.id)
      .order('created_at', { ascending: false })
      .limit(1);
    expect(error).toBeNull();
    expect(audit?.[0]).toMatchObject({ actor_id: SEED.ojt4.id, action: 'update', after_data: { contact_no: value } });
  });

  it('TC-ST-OJT-05: a facilitator changes the own contact number; an empty text clears it', async () => {
    const [set] = await push(fac, [profileOp(SEED.fac1.id, { contact_no: '+63 (2) 8123-4567' })]);
    expect(set).toMatchObject({ result: 'applied', record: { contact_no: '+63 (2) 8123-4567' } });
    const [cleared] = await push(fac, [profileOp(SEED.fac1.id, { contact_no: '' })]);
    expect(cleared).toMatchObject({ result: 'applied', record: { contact_no: null } });
    expect(await contactOf(fac, SEED.fac1.id)).toBeNull();
  });

  it('TC-ST-OJT-05: the row of a different user is forbidden', async () => {
    const [result] = await push(ojt, [profileOp(SEED.ojt6.id, { contact_no: '09170000000' })]);
    expect(result).toMatchObject({ result: 'rejected', cause: 'forbidden' });
  });

  it('TC-ST-OJT-05: only contact_no can change, and the column check stays', async () => {
    const before = await contactOf(ojt, SEED.ojt4.id);
    const results = await push(ojt, [
      profileOp(SEED.ojt4.id, { contact_no: '09171234567', full_name: 'Changed Name' }),
      profileOp(SEED.ojt4.id, { role: 'admin' }),
      profileOp(SEED.ojt4.id, { contact_no: 12345 }),
      profileOp(SEED.ojt4.id, { contact_no: 'call me' }),
      profileOp(SEED.ojt4.id, { contact_no: '0'.repeat(21) }),
    ]);
    expect(results.map((r) => r.cause)).toEqual(['invalid_data', 'invalid_data', 'invalid_data', 'invalid_data', 'invalid_data']);
    const { data } = await ojt.from('profiles').select('role, full_name, contact_no').eq('id', SEED.ojt4.id).single();
    expect(data).toMatchObject({ role: 'ojt', contact_no: before });
    expect((data as { full_name: string }).full_name).not.toBe('Changed Name');
  });

  it('TC-ST-OJT-05: a profile create or delete is not supported', async () => {
    const results = await push(ojt, [
      profileOp(SEED.ojt4.id, { contact_no: '09171234567' }, { op_type: 'create' }),
      profileOp(SEED.ojt4.id, { contact_no: '09171234567' }, { op_type: 'delete' }),
    ]);
    expect(results.map((r) => [r.result, r.cause])).toEqual([
      ['rejected', 'unsupported'],
      ['rejected', 'unsupported'],
    ]);
  });
});
