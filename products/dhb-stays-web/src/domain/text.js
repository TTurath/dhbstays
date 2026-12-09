// Converts Arabic-Indic (٠-٩) and Eastern Arabic-Indic (۰-۹) digits to Latin digits.
export function toLatinDigits(s) {
  return String(s ?? '').replace(/[٠-٩]/g, (c) => String(c.charCodeAt(0) - 0x0660))
    .replace(/[۰-۹]/g, (c) => String(c.charCodeAt(0) - 0x06F0));
}

export function clean(s, max = 200) {
  return String(s ?? '').replace(/[\u0000-\u001F\u007F]/g, ' ').trim().slice(0, max);
}

// Normalizes a phone number to E.164-ish form (+<digits>). Egyptian local numbers
// (01xxxxxxxxx) become +201xxxxxxxxx. Returns '' when there are too few digits.
// Like clean() but keeps line breaks (for notes).
export function cleanMultiline(s, max = 2000) {
  return String(s ?? '').replace(/\r\n?/g, '\n').replace(/[\u0000-\u0009\u000B-\u001F\u007F]/g, ' ').trim().slice(0, max);
}

export function normalizePhone(raw) {
  let s = toLatinDigits(raw).trim();
  const plus = s.startsWith('+') || s.startsWith('00');
  let digits = s.replace(/\D/g, '');
  if (s.startsWith('00')) digits = digits.slice(2);
  if (!plus && digits.length === 11 && digits.startsWith('01')) digits = '20' + digits.slice(1);
  if (digits.length < 8 || digits.length > 15) return '';
  return '+' + digits;
}

export function toInt(v, { min = 0, max = Number.MAX_SAFE_INTEGER } = {}) {
  const n = Number.parseInt(toLatinDigits(v), 10);
  if (!Number.isFinite(n) || n < min || n > max) return null;
  return n;
}
