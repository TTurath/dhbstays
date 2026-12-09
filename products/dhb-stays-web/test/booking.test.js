import { test, before, after, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { startDb, reset, addUser, addUnit } from './helpers.js';
import { validateReservation, saveReservation, changeStatus, BookingError } from '../src/domain/reservations.js';

let ctx; let user; let unitId;
before(async () => { ctx = await startDb(); });
after(async () => { await ctx.stop(); });
beforeEach(async () => {
  await reset(ctx.db);
  user = await addUser(ctx.db, 'fo', 'front_office');
  unitId = await addUnit(ctx.db, 'DT-1');
});

function input(over = {}) {
  const { value, errors } = validateReservation({
    unitId: String(unitId), guestName: 'Guest', checkIn: '2027-01-10', checkOut: '2027-01-13', channel: 'whatsapp', ...over,
  });
  assert.deepEqual(errors, {});
  return value;
}
const book = (over) => saveReservation(ctx, user, input(over));
async function rejects(promise, field, key) {
  await assert.rejects(promise, (e) => e instanceof BookingError && e.errors[field] === key);
}

test('overlapping confirmed stays on the same unit are refused', async () => {
  await book();
  await rejects(book({ checkIn: '2027-01-12', checkOut: '2027-01-15' }), 'checkIn', 'err.overlap');
  await rejects(book({ checkIn: '2027-01-08', checkOut: '2027-01-11' }), 'checkIn', 'err.overlap');
  await rejects(book({ checkIn: '2027-01-11', checkOut: '2027-01-12' }), 'checkIn', 'err.overlap');
});

test('back-to-back stays are allowed (check-out day = next check-in day)', async () => {
  await book();
  await book({ checkIn: '2027-01-13', checkOut: '2027-01-14' });
  await book({ checkIn: '2027-01-08', checkOut: '2027-01-10' });
  assert.equal(await ctx.db.collection('reservations').countDocuments(), 3);
});

test('inquiries and cancelled bookings do not hold the unit', async () => {
  await book({ status: 'inquiry' });
  const id = await book();
  await changeStatus(ctx, user, id, 'cancelled');
  await book();
});

test('another unit can be booked for the same dates', async () => {
  await book();
  const other = await addUnit(ctx.db, 'DT-2');
  await book({ unitId: String(other) });
});

test('parallel bookings of the same nights: exactly one wins', async () => {
  const results = await Promise.allSettled(Array.from({ length: 8 }, () => book()));
  assert.equal(results.filter((r) => r.status === 'fulfilled').length, 1);
  for (const r of results.filter((x) => x.status === 'rejected')) assert.equal(r.reason.errors?.checkIn, 'err.overlap');
  assert.equal(await ctx.db.collection('reservations').countDocuments({ status: 'confirmed' }), 1);
});

test('capacity and out-of-service units are enforced', async () => {
  await rejects(book({ adults: '2', children: '1' }), 'adults', 'err.capacity');
  await ctx.db.collection('units').updateOne({ _id: unitId }, { $set: { status: 'out_of_service' } });
  await rejects(book(), 'unitId', 'err.unitUnavailable');
});

test('re-confirming a cancelled booking re-checks overlap', async () => {
  const first = await book();
  await changeStatus(ctx, user, first, 'cancelled');
  await book();
  await rejects(changeStatus(ctx, user, first, 'confirmed'), 'checkIn', 'err.overlap');
});

test('editing a booking does not clash with itself', async () => {
  const id = await book();
  await saveReservation(ctx, user, input({ checkOut: '2027-01-14', guestName: 'Renamed' }), id);
  const r = await ctx.db.collection('reservations').findOne({ _id: id });
  assert.equal(r.guestName, 'Renamed');
  assert.equal(r.nights, 4);
});

test('check-in, check-out marks the unit dirty; illegal jumps are refused', async () => {
  const id = await book();
  await rejects(changeStatus(ctx, user, id, 'checked_out'), 'status', 'err.transition');
  await changeStatus(ctx, user, id, 'checked_in');
  await rejects(changeStatus(ctx, user, id, 'cancelled'), 'status', 'err.transition');
  await changeStatus(ctx, user, id, 'checked_out');
  assert.equal((await ctx.db.collection('units').findOne({ _id: unitId })).status, 'dirty');
  assert.ok(await ctx.db.collection('audit').countDocuments({ entity: 'reservation' }) >= 3);
});

test('the same channel booking ref cannot be entered twice', async () => {
  await book({ channel: 'airbnb', channelRef: 'HM123' });
  const other = await addUnit(ctx.db, 'DT-2');
  await rejects(book({ unitId: String(other), channel: 'airbnb', channelRef: 'HM123' }), 'channelRef', 'err.duplicate');
  await book({ unitId: String(other), channel: 'booking', channelRef: 'HM123' });
});

test('checking out through the edit form also marks the unit dirty', async () => {
  const id = await book();
  await changeStatus(ctx, user, id, 'checked_in');
  await saveReservation(ctx, user, input({ status: 'checked_out' }), id);
  assert.equal((await ctx.db.collection('units').findOne({ _id: unitId })).status, 'dirty');
});
