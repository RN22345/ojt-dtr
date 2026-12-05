// In-memory SQLite adapter for tests (test plan, section 3.3, layer 1; QR-FL-04).
// It uses sql.js (SQLite compiled to WebAssembly), so that the tests run the real SQL of the app.
// DEF-024: the writes and the transactions go through a queue, the same as in the mobile adapter.
import initSqlJs, { Database } from 'sql.js';
import { LocalDb, Row, SerialQueue, SqlValue } from './local-db';

export class SqlJsDb implements LocalDb {
  private readonly queue = new SerialQueue();

  /** The handle of an open transaction. Its calls do not wait for the queue. */
  private readonly tx: LocalDb = {
    execute: async (sql) => {
      this.db.exec(sql);
    },
    run: async (sql, params = []) => {
      this.db.run(sql, [...params]);
    },
    query: (sql, params) => this.query(sql, params),
    transaction: (work) => work(this.tx),
    close: () => this.close(),
  };

  private constructor(private readonly db: Database) {}

  static async create(): Promise<SqlJsDb> {
    const SQL = await initSqlJs();
    return new SqlJsDb(new SQL.Database());
  }

  async execute(sql: string): Promise<void> {
    await this.queue.run(() => this.tx.execute(sql));
  }

  async run(sql: string, params: readonly SqlValue[] = []): Promise<void> {
    await this.queue.run(() => this.tx.run(sql, params));
  }

  async query<T extends Row = Row>(sql: string, params: readonly SqlValue[] = []): Promise<T[]> {
    const stmt = this.db.prepare(sql, [...params]);
    const rows: T[] = [];
    try {
      while (stmt.step()) {
        rows.push(stmt.getAsObject() as T);
      }
    } finally {
      stmt.free();
    }
    return rows;
  }

  transaction<T>(work: (db: LocalDb) => Promise<T>): Promise<T> {
    return this.queue.run(async () => {
      this.db.exec('begin');
      try {
        const result = await work(this.tx);
        this.db.exec('commit');
        return result;
      } catch (error) {
        this.db.exec('rollback');
        throw error;
      }
    });
  }

  async close(): Promise<void> {
    this.db.close();
  }
}
