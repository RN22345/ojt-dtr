// FR-PROF-02: the check of a contact number before the save. The server column check is the same
// (`^[0-9+() -]{0,20}$`). An empty text is correct: it clears the number.

const ALLOWED = /^[0-9+() -]{1,20}$/;
const MIN_DIGITS = 7;

/** True if the text is empty, or has only digits, spaces, and `+ ( ) -`, 20 characters or less, and 7 digits or more. */
export function isValidContactNo(value: string): boolean {
  const text = value.trim();
  if (text === '') {
    return true;
  }
  return ALLOWED.test(text) && (text.match(/[0-9]/g)?.length ?? 0) >= MIN_DIGITS;
}
