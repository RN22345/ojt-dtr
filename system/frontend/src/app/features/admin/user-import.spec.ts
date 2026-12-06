import { ADM_STRINGS } from '../../shared/strings-adm';
import { parseCsv, parseUserImport } from './user-import';

const t = ADM_STRINGS.importUsers;

describe('TC-CI-ADM-02 (unit part): CSV parse (RFC 4180, FR-ADM-05)', () => {
  it('reads quoted fields with commas, quotes, and line breaks; CRLF and LF; a BOM; empty lines', () => {
    const text = '﻿a,b,c\r\n"x, y","say ""hi""","two\nlines"\n\nlast,,\n';
    expect(parseCsv(text)).toEqual([
      ['a', 'b', 'c'],
      ['x, y', 'say "hi"', 'two\nlines'],
      ['last', '', ''],
    ]);
  });

  it('reads a last line with no line break, and gives nothing for an empty text', () => {
    expect(parseCsv('a,b\n1,2')).toEqual([['a', 'b'], ['1', '2']]);
    expect(parseCsv('')).toEqual([]);
    expect(parseCsv('﻿\r\n')).toEqual([]);
  });
});

describe('TC-CI-ADM-02 (unit part): user import rows (FR-ADM-05)', () => {
  const header = 'Email , Full_Name,role,password,contact_no,notes';

  it('makes the form of each row with trimmed values; the column order and the letter case of the header do not matter', () => {
    const result = parseUserImport(`${header}\n ANA@plv.edu.ph ,"Cruz, Ana",OJT,password1, 0917 123 4567 ,x\nben@plv.edu.ph,Ben Reyes,facilitator,password2,,`);
    expect(result).toEqual({
      ok: true,
      rows: [
        { line: 2, errors: [], form: { email: 'ana@plv.edu.ph', fullName: 'Cruz, Ana', role: 'ojt', password: 'password1', contactNo: '0917 123 4567' } },
        { line: 3, errors: [], form: { email: 'ben@plv.edu.ph', fullName: 'Ben Reyes', role: 'facilitator', password: 'password2', contactNo: '' } },
      ],
    });
  });

  it('gives the errors of each row with the column name (the checks of the New user form)', () => {
    const result = parseUserImport(`${header}\nana@,  ,boss,short,call me,\nana@plv.edu.ph,Ana,ojt,password1,,\nANA@plv.edu.ph,Ana 2,admin,password1,,`);
    if (!result.ok) throw new Error(result.error);
    const [bad, good, dup] = result.rows;
    expect(bad.errors).toEqual([
      `email: ${ADM_STRINGS.fields.email}`,
      `password: ${ADM_STRINGS.fields.password}`,
      `full_name: ${ADM_STRINGS.fields.required}`,
      `contact_no: ${ADM_STRINGS.fields.contact}`,
      `role: ${ADM_STRINGS.fields.required}`,
    ]);
    expect(good.errors).toEqual([]);
    expect(dup.errors).toEqual([t.duplicateEmail]);
  });

  it('refuses a file with no rows, a missing column, or too many rows', () => {
    expect(parseUserImport('')).toEqual({ ok: false, error: t.empty });
    expect(parseUserImport(`${header}\n`)).toEqual({ ok: false, error: t.empty });
    expect(parseUserImport('email,full_name\na@b.co,A')).toEqual({ ok: false, error: t.missingColumns('password, role') });
    const many = Array.from({ length: 501 }, (_, i) => `u${i}@plv.edu.ph,U ${i},ojt,password1`).join('\n');
    expect(parseUserImport(`email,full_name,role,password\n${many}`)).toEqual({ ok: false, error: t.tooMany(500) });
  });

  it('(review fix) the line of a row is the file line, also after an empty line or a quoted line break', () => {
    const result = parseUserImport(`${header}\n\nana@plv.edu.ph,"Ana\nCruz",ojt,password1,,\nben@plv.edu.ph,Ben,ojt,password1,,`);
    if (!result.ok) throw new Error(result.error);
    expect(result.rows.map((r) => r.line)).toEqual([3, 5]);
  });

  it('(review fix) refuses a file that ends in a quoted field with no end quote', () => {
    expect(parseUserImport(`${header}\nana@plv.edu.ph,"Ana,ojt,password1,,`)).toEqual({ ok: false, error: t.unclosedQuote });
  });
});
