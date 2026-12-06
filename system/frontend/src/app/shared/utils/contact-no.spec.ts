import { isValidContactNo } from './contact-no';

describe('FR-PROF-02 contact number check (TC-ST-OJT-05 unit part)', () => {
  it('accepts an empty text, a mobile number, and a number with + ( ) - and spaces', () => {
    for (const value of ['', '   ', '09171234567', '+639171234567', '+63 (2) 8123-4567', ' 0917 123 4567 ']) {
      expect(isValidContactNo(value), value).toBe(true);
    }
  });

  it('refuses letters, other symbols, more than 20 characters, and fewer than 7 digits', () => {
    for (const value of ['call me', '0917-123-456x', '0917.123.4567', '0'.repeat(21), '123456', '+()-']) {
      expect(isValidContactNo(value), value).toBe(false);
    }
  });
});
