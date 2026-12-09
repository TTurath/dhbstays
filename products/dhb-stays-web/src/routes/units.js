import { Router } from 'express';
import { requireUser, requireRole } from '../auth.js';
import { validateUnit, LOCATIONS, UNIT_TYPES, UNIT_STATUSES } from '../domain/units.js';
import { audit } from '../domain/audit.js';
import { oid, notFound } from './util.js';

const HOUSEKEEPING_STATUSES = ['ready', 'dirty', 'maintenance'];

export default function unitRoutes({ db }) {
  const r = Router();
  const units = db.collection('units');
  const opts = { LOCATIONS, UNIT_TYPES, UNIT_STATUSES };

  r.get('/units', requireUser, async (req, res) => {
    const list = await units.find({}).sort({ location: 1, code: 1 }).toArray();
    res.render('units/index', { units: list });
  });

  r.get('/units/new', requireRole('admin'), (req, res) => {
    res.render('units/form', { ...opts, unit: { active: true, status: 'ready', capacity: 2, basePrice: 0 }, errors: {}, action: '/units' });
  });

  r.post('/units', requireRole('admin'), async (req, res) => {
    const { value, errors } = validateUnit(req.body);
    if (!Object.keys(errors).length) {
      try {
        const now = new Date();
        const { insertedId } = await units.insertOne({ ...value, bookingRev: 0, createdAt: now, updatedAt: now });
        await audit(db, req.user, 'create', 'unit', insertedId, { code: value.code });
        return res.redirect(303, '/units?saved=1');
      } catch (e) {
        if (e.code !== 11000) throw e;
        errors.code = 'err.duplicate';
      }
    }
    res.status(422).render('units/form', { ...opts, unit: value, errors, action: '/units' });
  });

  r.get('/units/:id/edit', requireRole('admin'), async (req, res) => {
    const id = oid(req.params.id);
    const unit = id && await units.findOne({ _id: id });
    if (!unit) return notFound(res);
    res.render('units/form', { ...opts, unit, errors: {}, action: `/units/${id}` });
  });

  r.post('/units/:id', requireRole('admin'), async (req, res) => {
    const id = oid(req.params.id);
    if (!id || !(await units.findOne({ _id: id }))) return notFound(res);
    const { value, errors } = validateUnit(req.body);
    if (!Object.keys(errors).length) {
      try {
        await units.updateOne({ _id: id }, { $set: { ...value, updatedAt: new Date() } });
        await db.collection('reservations').updateMany({ unitId: id }, { $set: { unitCode: value.code } });
        await audit(db, req.user, 'update', 'unit', id, { code: value.code });
        return res.redirect(303, '/units?saved=1');
      } catch (e) {
        if (e.code !== 11000) throw e;
        errors.code = 'err.duplicate';
      }
    }
    res.status(422).render('units/form', { ...opts, unit: { ...value, _id: id }, errors, action: `/units/${id}` });
  });

  r.get('/housekeeping', requireRole('admin', 'front_office', 'housekeeping'), async (req, res) => {
    const list = await units.find({ active: true }).sort({ status: 1, location: 1, code: 1 }).toArray();
    res.render('housekeeping', { units: list, HOUSEKEEPING_STATUSES });
  });

  r.post('/units/:id/status', requireRole('admin', 'front_office', 'housekeeping'), async (req, res) => {
    const id = oid(req.params.id);
    const status = String(req.body.status || '');
    if (!id || !HOUSEKEEPING_STATUSES.includes(status)) return notFound(res);
    const result = await units.updateOne({ _id: id, status: { $ne: 'out_of_service' } }, { $set: { status, updatedAt: new Date() } });
    if (result.matchedCount) await audit(db, req.user, 'status', 'unit', id, { status });
    res.redirect(303, '/housekeeping?saved=1');
  });

  return r;
}
