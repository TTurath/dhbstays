import { Router } from 'express';
import { requireRole } from '../auth.js';
import {
  validateReservation, saveReservation, changeStatus, BookingError,
  CHANNELS, RES_STATUSES, canTransition,
} from '../domain/reservations.js';
import { isIsoDate, todayIn, addDays } from '../domain/dates.js';
import { clean, toLatinDigits } from '../domain/text.js';
import { count } from '../metrics.js';
import { oid, notFound, escapeRegex } from './util.js';

const READERS = ['admin', 'front_office', 'viewer'];
const WRITERS = ['admin', 'front_office'];
const STATUS_ACTIONS = ['confirmed', 'checked_in', 'checked_out', 'cancelled'];

export default function reservationRoutes(ctx) {
  const { db, config } = ctx;
  const r = Router();
  const R = db.collection('reservations');
  const unitList = () => db.collection('units').find({ active: true }).sort({ code: 1 }).toArray();
  const formOpts = async () => ({ units: await unitList(), CHANNELS, RES_STATUSES });

  r.get('/reservations', requireRole(...READERS), async (req, res) => {
    const today = todayIn(config.timezone);
    const q = req.query;
    const f = {
      from: isIsoDate(q.from) ? q.from : '',
      to: isIsoDate(q.to) ? q.to : '',
      status: RES_STATUSES.includes(q.status) ? q.status : '',
      unitId: oid(String(q.unitId || '')) ? String(q.unitId) : '',
      q: clean(q.q, 60),
    };
    const query = {};
    // A stay is shown when any of its nights falls inside [from, to].
    if (f.from) query.checkOut = { $gt: f.from };
    if (f.to) query.checkIn = { $lte: f.to };
    if (!f.from && !f.to && !f.q) query.checkOut = { $gte: today };
    if (f.status) query.status = f.status;
    if (f.unitId) query.unitId = oid(f.unitId);
    if (f.q) {
      const digits = toLatinDigits(f.q).replace(/\D/g, '');
      query.$or = [{ guestName: { $regex: escapeRegex(f.q), $options: 'i' } }, { channelRef: f.q }];
      if (digits.length >= 4) query.$or.push({ phone: { $regex: escapeRegex(digits) } });
    }
    const list = await R.find(query).sort({ checkIn: 1, unitCode: 1 }).limit(200).toArray();
    res.render('reservations/index', { list, f, units: await unitList(), RES_STATUSES });
  });

  r.get('/reservations/new', requireRole(...WRITERS), async (req, res) => {
    const today = todayIn(config.timezone);
    const checkIn = isIsoDate(req.query.checkIn) ? req.query.checkIn : today;
    const reservation = {
      unitId: oid(String(req.query.unitId || '')) || '', checkIn, checkOut: addDays(checkIn, 1),
      adults: 1, children: 0, channel: 'whatsapp', status: 'confirmed', total: 0, paid: 0,
    };
    res.render('reservations/form', { ...(await formOpts()), reservation, errors: {}, action: '/reservations' });
  });

  r.post('/reservations', requireRole(...WRITERS), async (req, res) => {
    const { value, errors } = validateReservation(req.body);
    if (!Object.keys(errors).length) {
      try {
        const id = await saveReservation(ctx, req.user, value);
        count('reservation.created', { channel: value.channel, status: value.status });
        return res.redirect(303, `/reservations/${id}?saved=1`);
      } catch (e) {
        if (!(e instanceof BookingError)) throw e;
        Object.assign(errors, e.errors);
      }
    }
    count('reservation.rejected', { reason: Object.values(errors)[0] || 'unknown' });
    res.status(422).render('reservations/form', { ...(await formOpts()), reservation: value, errors, action: '/reservations' });
  });

  r.get('/reservations/:id', requireRole(...READERS), async (req, res) => {
    const id = oid(req.params.id);
    const reservation = id && await R.findOne({ _id: id });
    if (!reservation) return notFound(res);
    const actions = STATUS_ACTIONS.filter((s) => s !== reservation.status && canTransition(reservation.status, s));
    res.render('reservations/show', { reservation, actions, error: req.query.error ? 'err.' + clean(req.query.error, 20) : null });
  });

  r.get('/reservations/:id/edit', requireRole(...WRITERS), async (req, res) => {
    const id = oid(req.params.id);
    const reservation = id && await R.findOne({ _id: id });
    if (!reservation) return notFound(res);
    res.render('reservations/form', { ...(await formOpts()), reservation, errors: {}, action: `/reservations/${id}` });
  });

  r.post('/reservations/:id', requireRole(...WRITERS), async (req, res) => {
    const id = oid(req.params.id);
    if (!id || !(await R.findOne({ _id: id }, { projection: { _id: 1 } }))) return notFound(res);
    const { value, errors } = validateReservation(req.body);
    if (!Object.keys(errors).length) {
      try {
        await saveReservation(ctx, req.user, value, id);
        count('reservation.updated', { channel: value.channel, status: value.status });
        return res.redirect(303, `/reservations/${id}?saved=1`);
      } catch (e) {
        if (!(e instanceof BookingError)) throw e;
        if (e.errors._ === 'notFound') return notFound(res);
        Object.assign(errors, e.errors);
      }
    }
    res.status(422).render('reservations/form', { ...(await formOpts()), reservation: { ...value, _id: id }, errors, action: `/reservations/${id}` });
  });

  r.post('/reservations/:id/status', requireRole(...WRITERS), async (req, res) => {
    const id = oid(req.params.id);
    const to = String(req.body.to || '');
    if (!id || !STATUS_ACTIONS.includes(to)) return notFound(res);
    try {
      await changeStatus(ctx, req.user, id, to);
      count(`reservation.${to}`);
      res.redirect(303, `/reservations/${id}?saved=1`);
    } catch (e) {
      if (!(e instanceof BookingError)) throw e;
      if (e.errors._ === 'notFound') return notFound(res);
      // Only the short error name travels in the URL; the page translates it.
      const key = String(Object.values(e.errors)[0] || 'err.transition').replace(/^err\./, '');
      res.redirect(303, `/reservations/${id}?error=${encodeURIComponent(key)}`);
    }
  });

  return r;
}
