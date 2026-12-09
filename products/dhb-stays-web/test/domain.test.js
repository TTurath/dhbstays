import { test } from 'node:test';
import assert from 'node:assert/strict';
import { normalizePhone, toInt, toLatinDigits, cleanMultiline } from '../src/domain/text.js';
import { nightsBetween, addDays, isIsoDate, todayIn } from '../src/domain/dates.js';
import { validateReservation, canTransition } from '../src/domain/reservations.js';
import { validateUnit } from '../src/domain/units.js';
import { makeSessionToken, readSessionToken, hashPassword, verifyPassword } from '../src/auth.js';
import { safeLocalPath } from '../src/routes/util.js';
import { dictionaries } from '../src/i18n.js';

test('phones: Egyptian local numbers and Arabic digits normalize to +20', () => {
  assert.equal(normalizePhone('01012345678'), '+201012345678');
  assert.equal(normalizePhone('٠١٠١٢٣٤٥٦٧٨'), '+201012345678');
  assert.equal(normalizePhone('+44 7700 900123'), '+447700900123');
  assert.equal(normalizePhone('00201012345678'), '+201012345678');
  assert.equal(normalizePhone('123'), '');
});

test('numbers and text', () => {
  assert.equal(toLatinDigits('٣٥'), '35');
  assert.equal(toInt('٣', { min: 1, max: 5 }), 3);
  assert.equal(toInt('9', { min: 1, max: 5 }), null);
  assert.equal(toInt('abc'), null);
  assert.equal(cleanMultiline('a\r\nb\u0007'), 'a\nb');
});

test('dates', () => {
  assert.equal(nightsBetween('2026-12-30', '2027-01-02'), 3);
  assert.equal(addDays('2026-02-28', 1), '2026-03-01');
  assert.ok(isIsoDate('2026-12-09'));
  assert.ok(!isIsoDate('2026-02-30'));
  assert.equal(todayIn('Africa/Cairo', new Date('2026-12-09T22:30:00Z')), '2026-12-10');
});

test('reservation validation', () => {
  const { errors } = validateReservation({ unitId: 'x', guestName: '', checkIn: '2026-12-10', checkOut: '2026-12-10', channel: 'fax' });
  assert.equal(errors.unitId, 'err.required');
  assert.equal(errors.guestName, 'err.required');
  assert.equal(errors.checkOut, 'err.dateOrder');
  assert.equal(errors.channel, 'err.choice');
  const ok = validateReservation({ unitId: '656565656565656565656565', guestName: 'A', checkIn: '2026-12-10', checkOut: '2026-12-13', channel: 'airbnb', phone: '01012345678' });
  assert.deepEqual(ok.errors, {});
  assert.equal(ok.value.nights, 3);
  assert.equal(ok.value.status, 'confirmed');
});

test('status transitions', () => {
  assert.ok(canTransition('confirmed', 'checked_in'));
  assert.ok(canTransition('checked_in', 'checked_out'));
  assert.ok(!canTransition('checked_out', 'checked_in'));
  assert.ok(!canTransition('checked_in', 'cancelled'));
  assert.ok(!canTransition('inquiry', 'checked_in'));
});

test('unit validation uppercases code and rejects bad input', () => {
  assert.equal(validateUnit({ code: 'dt-1', name: 'x', location: 'nile', type: 'studio', capacity: '2' }).value.code, 'DT-1');
  const { errors } = validateUnit({ code: 'bad code!', name: '', location: 'mars', type: 'castle', capacity: '0' });
  assert.deepEqual(Object.keys(errors).sort(), ['capacity', 'code', 'location', 'name', 'type']);
});

test('session tokens: tamper, expiry and version are enforced', () => {
  const secret = 's'.repeat(40);
  const tok = makeSessionToken('656565656565656565656565', secret, 7, { version: 3 });
  assert.equal(readSessionToken(tok, secret).v, 3);
  assert.equal(readSessionToken(tok, 'other'.repeat(10)), null);
  const [p, mac] = tok.split('.');
  assert.equal(readSessionToken(`${p}x.${mac}`, secret), null);
  assert.equal(readSessionToken(tok, secret, Date.now() + 8 * 86400000), null);
});

test('passwords hash and verify', async () => {
  const h = await hashPassword('correct-horse-battery');
  assert.ok(await verifyPassword('correct-horse-battery', h));
  assert.ok(!(await verifyPassword('wrong-password!', h)));
  assert.ok(!(await verifyPassword('x', 'garbage')));
});

test('redirects stay on this site', () => {
  assert.equal(safeLocalPath('http://evil.example/x', 'app.test'), '/');
  assert.equal(safeLocalPath('//evil.example/x', 'app.test'), '/');
  assert.equal(safeLocalPath('http://app.test/units?a=1', 'app.test'), '/units?a=1');
});

test('Arabic and English dictionaries have the same keys', () => {
  assert.deepEqual(Object.keys(dictionaries.ar).sort(), Object.keys(dictionaries.en).sort());
});
