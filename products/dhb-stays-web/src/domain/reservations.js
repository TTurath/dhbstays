import { ObjectId } from 'mongodb';
import { clean, cleanMultiline, normalizePhone, toInt } from './text.js';
import { isIsoDate, nightsBetween } from './dates.js';
import { audit } from './audit.js';

export const CHANNELS = ['website', 'whatsapp', 'airbnb', 'booking', 'walk_in', 'other'];
export const RES_STATUSES = ['inquiry', 'confirmed', 'checked_in', 'checked_out', 'cancelled'];
// Statuses that hold the unit: two of these may never overlap on the same unit.
export const BLOCKING = ['confirmed', 'checked_in'];

// Allowed status changes. Same-status "changes" are always allowed (plain edits).
const TRANSITIONS = {
  inquiry: ['confirmed', 'cancelled'],
  confirmed: ['checked_in', 'cancelled', 'inquiry'],
  checked_in: ['checked_out'],
  checked_out: [],
  cancelled: ['inquiry', 'confirmed'],
};

export function canTransition(from, to) {
  return from === to || (TRANSITIONS[from] || []).includes(to);
}

export class BookingError extends Error {
  constructor(errors) { super('Invalid reservation'); this.errors = errors; }
}

export function validateReservation(input) {
  const errors = {};
  const phoneRaw = clean(input.phone, 40);
  const value = {
    unitId: ObjectId.isValid(input.unitId) ? new ObjectId(String(input.unitId)) : null,
    guestName: clean(input.guestName, 120),
    phone: phoneRaw ? normalizePhone(phoneRaw) : '',
    nationality: clean(input.nationality, 60),
    adults: toInt(input.adults ?? 1, { min: 1, max: 20 }),
    children: toInt(input.children || 0, { min: 0, max: 20 }),
    checkIn: clean(input.checkIn, 10),
    checkOut: clean(input.checkOut, 10),
    channel: clean(input.channel, 20),
    channelRef: clean(input.channelRef, 60) || undefined,
    status: clean(input.status || 'confirmed', 20),
    total: toInt(input.total || 0, { min: 0, max: 100_000_000 }),
    paid: toInt(input.paid || 0, { min: 0, max: 100_000_000 }),
    notes: cleanMultiline(input.notes, 2000),
  };
  if (!value.unitId) errors.unitId = 'err.required';
  if (!value.guestName) errors.guestName = 'err.required';
  if (phoneRaw && !value.phone) errors.phone = 'err.phone';
  if (value.adults === null) errors.adults = 'err.number';
  if (value.children === null) errors.children = 'err.number';
  if (!isIsoDate(value.checkIn)) errors.checkIn = 'err.date';
  if (!isIsoDate(value.checkOut)) errors.checkOut = 'err.date';
  if (!errors.checkIn && !errors.checkOut && value.checkOut <= value.checkIn) errors.checkOut = 'err.dateOrder';
  if (!CHANNELS.includes(value.channel)) errors.channel = 'err.choice';
  if (!RES_STATUSES.includes(value.status)) errors.status = 'err.choice';
  if (value.total === null) errors.total = 'err.number';
  if (value.paid === null) errors.paid = 'err.number';
  if (!errors.checkIn && !errors.checkOut) value.nights = nightsBetween(value.checkIn, value.checkOut);
  return { value, errors };
}

// Finds a blocking reservation on the same unit whose dates overlap [checkIn, checkOut).
// Back-to-back stays (one checks out the day the next checks in) do not overlap.
export function findOverlap(db, { unitId, checkIn, checkOut, excludeId }, session) {
  const q = {
    unitId, status: { $in: BLOCKING },
    checkIn: { $lt: checkOut }, checkOut: { $gt: checkIn },
  };
  if (excludeId) q._id = { $ne: excludeId };
  return db.collection('reservations').findOne(q, { session });
}

// Creates or updates a reservation inside a transaction. Touching the unit document first
// makes concurrent bookings of the same unit conflict, so the driver retries one of them
// and it then sees the other's reservation: no double booking even under races.
export async function saveReservation({ client, db }, user, value, existingId = null) {
  const session = client.startSession();
  try {
    return await session.withTransaction(async () => {
      const unit = await db.collection('units').findOneAndUpdate(
        { _id: value.unitId }, { $inc: { bookingRev: 1 } }, { session, returnDocument: 'after' });
      if (!unit) throw new BookingError({ unitId: 'err.required' });

      let existing = null;
      if (existingId) {
        existing = await db.collection('reservations').findOne({ _id: existingId }, { session });
        if (!existing) throw new BookingError({ _: 'notFound' });
        if (!canTransition(existing.status, value.status)) throw new BookingError({ status: 'err.transition' });
      }
      if (BLOCKING.includes(value.status)) {
        if (!unit.active || unit.status === 'out_of_service') throw new BookingError({ unitId: 'err.unitUnavailable' });
        if (value.adults + value.children > unit.capacity) throw new BookingError({ adults: 'err.capacity' });
        const clash = await findOverlap(db, { ...value, excludeId: existingId }, session);
        if (clash) throw new BookingError({ checkIn: 'err.overlap' });
      }
      if (value.channelRef) {
        const dup = await db.collection('reservations').findOne(
          { channel: value.channel, channelRef: value.channelRef, ...(existingId ? { _id: { $ne: existingId } } : {}) }, { session });
        if (dup) throw new BookingError({ channelRef: 'err.duplicate' });
      }

      const doc = { ...value, unitCode: unit.code, updatedAt: new Date(), updatedBy: user.username };
      if (!doc.channelRef) delete doc.channelRef;
      if (existing) {
        const update = { $set: doc };
        if (!value.channelRef) update.$unset = { channelRef: '' };
        await db.collection('reservations').updateOne({ _id: existingId }, update, { session });
        if (value.status === 'checked_out' && existing.status !== 'checked_out') {
          // Same rule as the check-out button: the unit needs cleaning.
          await db.collection('units').updateOne({ _id: value.unitId, status: { $ne: 'out_of_service' } },
            { $set: { status: 'dirty', updatedAt: new Date() } }, { session });
        }
        await audit(db, user, 'update', 'reservation', existingId, { status: [existing.status, value.status] }, session);
        return existingId;
      }
      doc.createdAt = doc.updatedAt; doc.createdBy = user.username;
      const { insertedId } = await db.collection('reservations').insertOne(doc, { session });
      await audit(db, user, 'create', 'reservation', insertedId, { unit: unit.code, checkIn: value.checkIn, checkOut: value.checkOut }, session);
      return insertedId;
    });
  } finally {
    await session.endSession();
  }
}

// Status-only change (check in, check out, cancel). Checking out marks the unit dirty.
export async function changeStatus({ client, db }, user, id, to) {
  const res = await db.collection('reservations').findOne({ _id: id });
  if (!res) throw new BookingError({ _: 'notFound' });
  if (!canTransition(res.status, to)) throw new BookingError({ status: 'err.transition' });
  if (BLOCKING.includes(to) && !BLOCKING.includes(res.status)) {
    // Re-entering a blocking status must pass the overlap check again.
    return saveReservation({ client, db }, user, { ...stripMeta(res), status: to }, id);
  }
  const session = client.startSession();
  try {
    await session.withTransaction(async () => {
      // Matching on the old status makes a concurrent change of the same booking fail cleanly.
      const { matchedCount } = await db.collection('reservations').updateOne({ _id: id, status: res.status },
        { $set: { status: to, updatedAt: new Date(), updatedBy: user.username } }, { session });
      if (!matchedCount) throw new BookingError({ status: 'err.transition' });
      if (to === 'checked_out') {
        await db.collection('units').updateOne({ _id: res.unitId, status: { $ne: 'out_of_service' } },
          { $set: { status: 'dirty', updatedAt: new Date() } }, { session });
      }
      await audit(db, user, to, 'reservation', id, { from: res.status }, session);
    });
  } finally {
    await session.endSession();
  }
  return id;
}

function stripMeta(r) {
  const { _id, createdAt, createdBy, updatedAt, updatedBy, unitCode, ...rest } = r;
  return rest;
}
