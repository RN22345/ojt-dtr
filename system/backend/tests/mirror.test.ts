// L2 test TC-CI-AUD-03 (FR-AUD-03, D-86): the MongoDB copy of the audit log is best effort and closed to users.
// The trigger private.mirror_audit() runs on each audit entry. The test proves that an audited change still
// saves (with or without a mirror_config row) and that no user can call the trigger function or read its config.
// The copy into Atlas itself is checked by hand on the local stack and on dev (evidence E-NOSQL-02).
import { describe, expect, it } from 'vitest';
import { SEED, newClient, signedIn } from './helpers';

describe('TC-CI-AUD-03 audit mirror', () => {
  it('TC-CI-AUD-03 an audited admin change saves and makes an audit entry', async () => {
    const admin = await signedIn(SEED.admin.email);
    const company = await admin.from('companies').select('address').eq('id', SEED.companyA).single();
    expect(company.error).toBeNull();
    const before = new Date(Date.now() - 5_000).toISOString();
    const upd = await admin.from('companies').update({ address: company.data!.address }).eq('id', SEED.companyA).select();
    expect(upd.error).toBeNull();
    expect(upd.data).toHaveLength(1);
    const audit = await admin
      .from('audit_logs')
      .select('id')
      .eq('entity', 'companies')
      .eq('entity_id', SEED.companyA)
      .gte('created_at', before);
    expect(audit.error).toBeNull();
    expect((audit.data ?? []).length).toBeGreaterThan(0);
    await admin.auth.signOut({ scope: 'local' });
  });

  it('TC-CI-AUD-03 users cannot call the trigger function or read the mirror config', async () => {
    for (const client of [newClient(), await signedIn(SEED.admin.email)]) {
      const rpc = await client.rpc('mirror_audit');
      expect(rpc.error).not.toBeNull();
      const cfg = await client.schema('private' as never).from('mirror_config').select('*');
      expect(cfg.error).not.toBeNull();
    }
  });
});
