// Local database adapter for the mobile app: @capacitor-community/sqlite (layer 1).
// Code other than this file and the plugin wrappers must not import the plugin (frontend rule 5).
import { CapacitorSQLite, SQLiteConnection, SQLiteDBConnection } from '@capacitor-community/sqlite';
import { LocalDb, Row, SerialQueue, SqlValue } from './local-db';

export const LOCAL_DB_NAME = 'ojtdtr';

export class CapacitorSqliteDb implements LocalDb {
  /** DEF-024: the writes and the transactions of this connection run one at a time. */
  private readonly queue = new SerialQueue();

  /** The handle of an open transaction. Its calls do not wait for the queue and do not start a plugin transaction. */
  private readonly tx: LocalDb = {
    execute: async (sql) => {
      await this.conn.execute(sql, false);
    },
    run: async (sql, params = []) => {
      await this.conn.run(sql, [...params], false);
    },
    query: (sql, params) => this.query(sql, params),
    transaction: (work) => work(this.tx),
    close: () => this.close(),
  };

  private constructor(
    private readonly sqlite: SQLiteConnection,
    private readonly conn: SQLiteDBConnection,
  ) {}

  /** Opens (and makes, if necessary) the database file. QR-SE-10 (encryption) is "Could": not used. */
  static async open(name = LOCAL_DB_NAME): Promise<CapacitorSqliteDb> {
    const sqlite = new SQLiteConnection(CapacitorSQLite);
    const consistent = (await sqlite.checkConnectionsConsistency()).result;
    const exists = (await sqlite.isConnection(name, false)).result;
    const conn =
      consistent && exists
        ? await sqlite.retrieveConnection(name, false)
        : await sqlite.createConnection(name, false, 'no-encryption', 1, false);
    await conn.open();
    return new CapacitorSqliteDb(sqlite, conn);
  }

  async execute(sql: string): Promise<void> {
    await this.queue.run(() => this.conn.execute(sql, true));
  }

  async run(sql: string, params: readonly SqlValue[] = []): Promise<void> {
    await this.queue.run(() => this.conn.run(sql, [...params], true));
  }

  async query<T extends Row = Row>(sql: string, params: readonly SqlValue[] = []): Promise<T[]> {
    const result = await this.conn.query(sql, [...params]);
    return (result.values ?? []) as T[];
  }

  transaction<T>(work: (db: LocalDb) => Promise<T>): Promise<T> {
    return this.queue.run(async () => {
      await this.conn.beginTransaction();
      try {
        const result = await work(this.tx);
        await this.conn.commitTransaction();
        return result;
      } catch (error) {
        await this.conn.rollbackTransaction();
        throw error;
      }
    });
  }

  async close(): Promise<void> {
    await this.sqlite.closeConnection(LOCAL_DB_NAME, false);
  }
}
