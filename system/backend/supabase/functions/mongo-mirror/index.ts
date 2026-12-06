// Edge Function mongo-mirror (FR-AUD-03, D-86).
// Request: POST from the database trigger private.mirror_audit() (pg_net), body = one audit_logs row as JSON,
// header x-mirror-secret = the shared secret. The function inserts one document into MongoDB Atlas
// (database logbound, collection activity_log). The audit ID is the document _id, so a repeat makes no copy.
// Secrets (function environment): MONGODB_URI (Atlas user with readWrite on logbound only), MIRROR_SECRET.
// The caller is the database, not a user, so the JWT check is off for this function (config.toml).
import { MongoClient } from 'npm:mongodb@6';

const KEEP_DAYS = 180;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

let client: MongoClient | null = null;
let ready: Promise<void> | null = null;

function reply(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

/** Compares two strings in constant time. */
function same(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

/** One client for each warm instance. The indexes are made once (createIndexes does nothing if they exist). */
function collection() {
  if (!client) {
    client = new MongoClient(Deno.env.get('MONGODB_URI') ?? '', { serverSelectionTimeoutMS: 5000, maxPoolSize: 2 });
  }
  const col = client.db('logbound').collection('activity_log');
  ready ??= col
    .createIndexes([
      { key: { entity: 1, created_at: -1 }, name: 'entity_time' },
      { key: { actor_id: 1, created_at: -1 }, name: 'actor_time' },
      { key: { expire_at: 1 }, name: 'expire_ttl', expireAfterSeconds: 0 },
    ])
    .then(() => undefined)
    .catch((e) => {
      ready = null;
      throw e;
    });
  return { col, ready };
}

/** The names of the top-level fields that the change made different. */
function changedFields(before: Record<string, unknown> | null, after: Record<string, unknown> | null): string[] {
  if (!before || !after) return [];
  return Object.keys(after).filter((k) => JSON.stringify(before[k]) !== JSON.stringify(after[k]));
}

Deno.serve(async (req) => {
  if (req.method !== 'POST') return reply(405, { error: 'method' });
  const secret = Deno.env.get('MIRROR_SECRET') ?? '';
  if (!secret || !same(req.headers.get('x-mirror-secret') ?? '', secret)) return reply(401, { error: 'secret' });

  let row: Record<string, unknown>;
  try {
    row = await req.json();
  } catch {
    return reply(400, { error: 'json' });
  }
  if (typeof row.id !== 'string' || !UUID.test(row.id) || typeof row.entity !== 'string' || typeof row.action !== 'string') {
    return reply(400, { error: 'row' });
  }

  const created = new Date(typeof row.created_at === 'string' ? row.created_at : Date.now());
  const before = (row.before_data ?? null) as Record<string, unknown> | null;
  const after = (row.after_data ?? null) as Record<string, unknown> | null;
  const doc = {
    _id: row.id,
    action: row.action,
    entity: row.entity,
    entity_id: row.entity_id ?? null,
    actor_id: row.actor_id ?? null,
    created_at: created,
    mirrored_at: new Date(),
    changed_fields: changedFields(before, after),
    before,
    after,
    source: 'supabase:audit_logs',
    expire_at: new Date(created.getTime() + KEEP_DAYS * 86_400_000),
  };

  try {
    const { col, ready } = collection();
    await ready;
    await col.insertOne(doc as never);
    return reply(200, { result: 'inserted', id: row.id });
  } catch (e) {
    if ((e as { code?: number }).code === 11000) return reply(200, { result: 'duplicate', id: row.id });
    console.error('mongo-mirror', (e as Error).name, (e as Error).message);
    return reply(502, { error: 'mongo' });
  }
});
