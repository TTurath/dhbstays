import { Router } from 'express';
import { requireUser } from '../auth.js';
import { todayIn } from '../domain/dates.js';

export default function dashboardRoutes({ db, config }) {
  const r = Router();
  r.get('/', requireUser, async (req, res) => {
    const today = todayIn(config.timezone);
    const R = db.collection('reservations');
    const [arrivals, departures, inHouse, toClean, activeUnits, occupied] = await Promise.all([
      R.find({ checkIn: today, status: 'confirmed' }).sort({ unitCode: 1 }).toArray(),
      R.find({ status: 'checked_in', checkOut: { $lte: today } }).sort({ unitCode: 1 }).toArray(),
      R.find({ status: 'checked_in' }).sort({ unitCode: 1 }).toArray(),
      db.collection('units').find({ status: 'dirty', active: true }).sort({ code: 1 }).toArray(),
      db.collection('units').countDocuments({ active: true, status: { $ne: 'out_of_service' } }),
      R.distinct('unitId', { status: { $in: ['confirmed', 'checked_in'] }, checkIn: { $lte: today }, checkOut: { $gt: today } }),
    ]);
    const occupancy = activeUnits ? Math.round((occupied.length / activeUnits) * 100) : 0;
    res.render('dashboard', { today, arrivals, departures, inHouse, toClean, occupancy, occupiedCount: occupied.length, activeUnits });
  });
  return r;
}
