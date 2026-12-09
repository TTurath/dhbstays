import { Router } from 'express';
import { requireRole, ROLES, hashPassword, validatePassword } from '../auth.js';
import { audit } from '../domain/audit.js';
import { clean } from '../domain/text.js';
import { oid, notFound } from './util.js';

const USERNAME = /^[a-z0-9._-]{3,40}$/;

export default function userRoutes({ db }) {
  const r = Router();
  const users = db.collection('users');
  const admin = requireRole('admin');
  const view = (u) => ({ _id: u._id, username: u.username, displayName: u.displayName, role: u.role, active: u.active, lastLoginAt: u.lastLoginAt });

  r.get('/users', admin, async (req, res) => {
    const list = await users.find({}, { projection: { passwordHash: 0 } }).sort({ active: -1, username: 1 }).toArray();
    res.render('users/index', { list });
  });

  r.get('/users/new', admin, (req, res) => {
    res.render('users/form', { ROLES, u: { role: 'front_office', active: true }, errors: {}, action: '/users', isNew: true });
  });

  r.post('/users', admin, async (req, res) => {
    const u = {
      username: clean(req.body.username, 40).toLowerCase(),
      displayName: clean(req.body.displayName, 80),
      role: clean(req.body.role, 20),
      active: true,
    };
    const password = String(req.body.password || '');
    const errors = {};
    if (!USERNAME.test(u.username)) errors.username = 'err.username';
    if (!u.displayName) errors.displayName = 'err.required';
    if (!ROLES.includes(u.role)) errors.role = 'err.choice';
    if (!validatePassword(password)) errors.password = 'err.password';
    if (!Object.keys(errors).length) {
      try {
        const now = new Date();
        const { insertedId } = await users.insertOne({ ...u, passwordHash: await hashPassword(password), tokenVersion: 0, createdAt: now, updatedAt: now });
        await audit(db, req.user, 'create', 'user', insertedId, { username: u.username, role: u.role });
        return res.redirect(303, '/users?saved=1');
      } catch (e) {
        if (e.code !== 11000) throw e;
        errors.username = 'err.duplicate';
      }
    }
    res.status(422).render('users/form', { ROLES, u, errors, action: '/users', isNew: true });
  });

  r.get('/users/:id/edit', admin, async (req, res) => {
    const id = oid(req.params.id);
    const u = id && await users.findOne({ _id: id });
    if (!u) return notFound(res);
    res.render('users/form', { ROLES, u: view(u), errors: {}, action: `/users/${id}`, isNew: false });
  });

  r.post('/users/:id', admin, async (req, res) => {
    const id = oid(req.params.id);
    const current = id && await users.findOne({ _id: id });
    if (!current) return notFound(res);
    const u = {
      displayName: clean(req.body.displayName, 80),
      role: clean(req.body.role, 20),
      active: req.body.active === 'on',
    };
    const password = String(req.body.password || '');
    const errors = {};
    const self = current._id.equals(req.user._id);
    if (!u.displayName) errors.displayName = 'err.required';
    if (!ROLES.includes(u.role)) errors.role = 'err.choice';
    if (password && !validatePassword(password)) errors.password = 'err.password';
    // An admin cannot lock themselves out (and so the last admin always stays an admin).
    if (self && (!u.active || u.role !== 'admin')) errors.role = 'err.self';
    if (Object.keys(errors).length) {
      return res.status(422).render('users/form', { ROLES, u: { ...view(current), ...u }, errors, action: `/users/${id}`, isNew: false });
    }
    const update = { $set: { ...u, updatedAt: new Date() } };
    // A new password or deactivation ends every existing session of that user.
    if (password) update.$set.passwordHash = await hashPassword(password);
    if (password || !u.active) update.$inc = { tokenVersion: 1 };
    await users.updateOne({ _id: id }, update);
    await audit(db, req.user, 'update', 'user', id, { role: u.role, active: u.active, passwordReset: !!password });
    res.redirect(303, '/users?saved=1');
  });

  return r;
}
