// FR-ADM-05: the user accounts of a CSV file. Pure functions: CSV parse (RFC 4180), header check, row check.
// Each row uses the form check of the "New user" form (validateUser), so the rules are the same.
import { AdminRole } from '../../data/admin/admin-models';
import { ADM_STRINGS } from '../../shared/strings-adm';
import { FieldErrors, UserForm, validateUser } from './admin-forms';

/** The CSV columns. `contact_no` is optional. Other columns are ignored. */
export const IMPORT_COLUMNS = ['email', 'password', 'full_name', 'role', 'contact_no'] as const;
const REQUIRED_COLUMNS = ['email', 'password', 'full_name', 'role'] as const;
const MAX_ROWS = 500;

export interface ImportRow {
  /** The line of the row in the file. The header is line 1. */
  line: number;
  form: UserForm;
  /** The error texts of the row. An empty list means that the row is ready. */
  errors: string[];
}

export type ImportParse = { ok: true; rows: ImportRow[] } | { ok: false; error: string };

/**
 * RFC 4180: fields with commas, quotes ("" in a quoted field), and line breaks in quotes. CRLF or LF.
 * A byte order mark at the start is removed. Empty lines are ignored.
 */
export function parseCsv(text: string): string[][] {
  const src = text.replace(/^\uFEFF/, '');
  const state: CsvState = { records: [], record: [], field: '', quoted: false };
  for (let i = 0; i < src.length; i++) {
    i = state.quoted ? quotedChar(state, src, i) : plainChar(state, src, i);
  }
  if (state.field !== '' || state.record.length > 0) {
    endRecord(state);
  }
  return state.records;
}

interface CsvState {
  records: string[][];
  record: string[];
  field: string;
  quoted: boolean;
}

/** One character in a quoted field. Gives the index of the last character that it used. */
function quotedChar(state: CsvState, src: string, i: number): number {
  if (src[i] !== '"') {
    state.field += src[i];
  } else if (src[i + 1] === '"') {
    state.field += '"';
    return i + 1;
  } else {
    state.quoted = false;
  }
  return i;
}

/** One character out of quotes. Gives the index of the last character that it used. */
function plainChar(state: CsvState, src: string, i: number): number {
  const c = src[i];
  if (c === '"') {
    state.quoted = true;
  } else if (c === ',') {
    state.record.push(state.field);
    state.field = '';
  } else if (c === '\n' || c === '\r') {
    endRecord(state);
    return c === '\r' && src[i + 1] === '\n' ? i + 1 : i;
  } else {
    state.field += c;
  }
  return i;
}

function endRecord(state: CsvState): void {
  state.record.push(state.field);
  if (state.record.length > 1 || state.record[0] !== '') {
    state.records.push(state.record);
  }
  state.record = [];
  state.field = '';
}

/** Reads the CSV text of a user import. Gives the checked rows, or the error of the whole file. */
export function parseUserImport(text: string): ImportParse {
  const t = ADM_STRINGS.importUsers;
  const [header, ...data] = parseCsv(text);
  if (!header) {
    return { ok: false, error: t.empty };
  }
  const names = header.map((h) => h.trim().toLowerCase());
  const missing = REQUIRED_COLUMNS.filter((c) => !names.includes(c));
  if (missing.length > 0) {
    return { ok: false, error: t.missingColumns(missing.join(', ')) };
  }
  if (data.length === 0) {
    return { ok: false, error: t.empty };
  }
  if (data.length > MAX_ROWS) {
    return { ok: false, error: t.tooMany(MAX_ROWS) };
  }
  const index = (c: string): number => names.indexOf(c);
  const seen = new Set<string>();
  const rows = data.map((cells, i): ImportRow => {
    const cell = (c: string): string => (index(c) >= 0 ? (cells[index(c)] ?? '').trim() : '');
    const form: UserForm = {
      email: cell('email').toLowerCase(),
      password: cell('password'),
      fullName: cell('full_name'),
      contactNo: cell('contact_no'),
      role: toRole(cell('role')),
    };
    const errors = fieldErrors(validateUser(form, 'create'));
    if (form.email && seen.has(form.email)) {
      errors.push(t.duplicateEmail);
    }
    seen.add(form.email);
    return { line: i + 2, form, errors };
  });
  return { ok: true, rows };
}

function toRole(value: string): AdminRole | '' {
  const role = value.toLowerCase();
  return role === 'ojt' || role === 'facilitator' || role === 'admin' ? role : '';
}

/** One text for each field error, with the column name, for example "role: This field is required.". */
function fieldErrors(errors: FieldErrors<keyof UserForm>): string[] {
  const column: Record<keyof UserForm, string> = {
    email: 'email',
    password: 'password',
    fullName: 'full_name',
    contactNo: 'contact_no',
    role: 'role',
  };
  return (Object.keys(errors) as (keyof UserForm)[]).map((k) => `${column[k]}: ${errors[k]}`);
}
