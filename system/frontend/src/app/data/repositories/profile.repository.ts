// Profile repository: the only path to profile data (frontend rule 3).
// It reads the server. On mobile it also keeps a local copy, so that the app opens offline (FR-AUTH-04).
// FR-PROF-02 (D-82): the user changes the own contact number offline. The change goes to the outbox.
import { Injectable, inject } from '@angular/core';
import { Role, isRole } from '../../core/auth/access';
import { SUPABASE } from '../../core/supabase.client';
import { LocalDbService } from '../local-db/local-db.service';
import { enqueue, findQueued, replacePayload } from '../sync/outbox';
import { nowIso } from '../../shared/utils/uuid';

export interface Profile {
  id: string;
  role: Role;
  fullName: string;
  status: 'active' | 'inactive';
}

interface ProfileRow {
  [key: string]: string | number | null;
  id: string;
  role: string;
  full_name: string;
  status: string;
}

function fromRow(row: ProfileRow): Profile | null {
  if (!isRole(row.role)) {
    return null;
  }
  return {
    id: row.id,
    role: row.role,
    fullName: row.full_name,
    status: row.status === 'active' ? 'active' : 'inactive',
  };
}

@Injectable({ providedIn: 'root' })
export class ProfileRepository {
  private readonly supabase = inject(SUPABASE);
  private readonly local = inject(LocalDbService);

  /** Keeps a local copy of the profile (mobile only). The web app does nothing here. */
  async cacheLocal(profile: Profile): Promise<void> {
    if (!this.local.available) {
      return;
    }
    const db = await this.local.db();
    await db.run(
      `insert into user_profile (id, role, full_name, status, sync_status) values (?, ?, ?, ?, 'synced')
       on conflict (id) do update set role = excluded.role, full_name = excluded.full_name, status = excluded.status`,
      [profile.id, profile.role, profile.fullName, profile.status],
    );
  }

  /** The local copy of the profile, or null (mobile only). */
  async getLocal(id: string): Promise<Profile | null> {
    if (!this.local.available) {
      return null;
    }
    const db = await this.local.db();
    const rows = await db.query<ProfileRow>(
      'select id, role, full_name, status from user_profile where id = ? and deleted_at is null',
      [id],
    );
    return rows[0] ? fromRow(rows[0]) : null;
  }

  /** FR-PROF-02: the own contact number from the pulled profile row, or '' (mobile only). */
  async contactNo(userId: string): Promise<string> {
    const db = await this.local.db();
    const rows = await db.query<{ contact_no: string | null }>('select contact_no from profiles where id = ?', [userId]);
    return rows[0]?.contact_no ?? '';
  }

  /**
   * FR-PROF-02 (D-82): saves the own contact number on the device and puts one update in the outbox.
   * An empty text clears the number. False if the profile row is not on the device yet (no pull since the login).
   */
  async saveContactNo(userId: string, value: string): Promise<boolean> {
    const contactNo = value.trim() || null;
    const db = await this.local.db();
    return db.transaction(async (tx) => {
      const rows = await tx.query<{ version: number }>('select version from profiles where id = ?', [userId]);
      if (!rows[0]) {
        return false;
      }
      await tx.run("update profiles set contact_no = ?, updated_at = ?, sync_status = 'pending' where id = ?", [contactNo, nowIso(), userId]);
      await tx.run('update user_profile set contact_no = ? where id = ?', [contactNo, userId]);
      const payload = { contact_no: contactNo };
      const queued = await findQueued(tx, 'profiles', userId);
      if (queued) {
        await replacePayload(tx, queued.opId, payload);
      } else {
        await enqueue(tx, { userId, entity: 'profiles', entityId: userId, opType: 'update', payload, baseVersion: rows[0].version });
      }
      return true;
    });
  }

  /** Gives the profile, or null if RLS does not show it. Throws on a network or server error. */
  async fetchById(id: string): Promise<Profile | null> {
    const { data, error } = await this.supabase
      .from('profiles')
      .select('id, role, full_name, status')
      .eq('id', id)
      .maybeSingle<ProfileRow>();
    if (error) {
      throw error;
    }
    return data ? fromRow(data) : null;
  }
}
