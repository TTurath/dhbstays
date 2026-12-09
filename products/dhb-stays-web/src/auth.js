import { scrypt as scryptCb, randomBytes, timingSafeEqual, createHmac } from 'node:crypto';
import { promisify } from 'node:util';
import { ObjectId } from 'mongodb';

const scrypt = promisify(scryptCb);
export const ROLES = ['admin', 'front_office', 'housekeeping', 'viewer'];
const COOKIE = 'dhb_sid';

// ---- passwords (scrypt, per-user salt) ----
export async function hashPassword(password) {
  const salt = randomBytes(16);
  const key = await scrypt(password, salt, 64);
  return `scrypt$${salt.toString('base64')}$${key.toString('base64')}`;
}

export async function verifyPassword(password, stored) {
  const [scheme, saltB64, keyB64] = String(stored || '').split('$');
  if (scheme !== 'scrypt' || !saltB64 || !keyB64) return false;
  const expected = Buffer.from(keyB64, 'base64');
  const actual = await scrypt(password, Buffer.from(saltB64, 'base64'), expected.length);
  return timingSafeEqual(expected, actual);
}

export function validatePassword(pw) {
  return typeof pw === 'string' && pw.length >= 10 && pw.length <= 200;
}

// ---- signed session cookie: base64url(json).hmac ----
function sign(data, secret) {
  return createHmac('sha256', secret).update(data).digest('base64url');
}

// `version` is the user's tokenVersion: bumping it (password change) logs out every old session.
export function makeSessionToken(userId, secret, days, { now = Date.now(), version = 0 } = {}) {
  const payload = Buffer.from(JSON.stringify({ uid: String(userId), v: version, exp: now + days * 86400000 })).toString('base64url');
  return `${payload}.${sign(payload, secret)}`;
}

export function readSessionToken(token, secret, now = Date.now()) {
  if (typeof token !== 'string') return null;
  const [payload, mac] = token.split('.');
  if (!payload || !mac) return null;
  const expected = Buffer.from(sign(payload, secret));
  const given = Buffer.from(mac);
  if (expected.length !== given.length || !timingSafeEqual(expected, given)) return null;
  try {
    const data = JSON.parse(Buffer.from(payload, 'base64url').toString());
    if (typeof data.exp !== 'number' || data.exp < now || !ObjectId.isValid(data.uid)) return null;
    return data;
  } catch { return null; }
}

export function parseCookies(header) {
  const out = {};
  for (const part of String(header || '').split(';')) {
    const i = part.indexOf('=');
    if (i > 0) out[part.slice(0, i).trim()] = decodeURIComponent(part.slice(i + 1).trim());
  }
  return out;
}

export function setSessionCookie(res, token, config) {
  res.cookie(COOKIE, token, {
    httpOnly: true, sameSite: 'lax', secure: config.production, path: '/',
    maxAge: config.sessionDays * 86400000,
  });
}

export function clearSessionCookie(res, config) {
  res.clearCookie(COOKIE, { httpOnly: true, sameSite: 'lax', secure: config.production, path: '/' });
}

// Loads req.user from the session cookie on every request, so a deactivated user or a
// changed role takes effect immediately.
export function sessionMiddleware(db, config) {
  return async (req, res, next) => {
    req.cookies = parseCookies(req.headers.cookie);
    const session = readSessionToken(req.cookies[COOKIE], config.sessionSecret);
    req.user = null;
    if (session) {
      const user = await db.collection('users').findOne({ _id: new ObjectId(session.uid), active: true });
      if (user && (user.tokenVersion ?? 0) === (session.v ?? 0)) req.user = user;
    }
    res.locals.user = req.user;
    next();
  };
}

export function requireUser(req, res, next) {
  if (!req.user) return res.redirect(303, '/login');
  next();
}

export function requireRole(...roles) {
  return (req, res, next) => {
    if (!req.user) return res.redirect(303, '/login');
    if (!roles.includes(req.user.role)) {
      return res.status(403).render('error', { message: res.locals.t('forbidden') });
    }
    next();
  };
}

// Blocks cross-site form posts (CSRF): a state-changing request must come from our own origin.
// SameSite=Lax cookies already stop most of these; this check covers older browsers.
export function sameOriginGuard(req, res, next) {
  if (['GET', 'HEAD', 'OPTIONS'].includes(req.method)) return next();
  const origin = req.headers.origin || req.headers.referer;
  if (!origin) return next(); // non-browser clients (no cookies sent cross-site by browsers without these)
  let host;
  try { host = new URL(origin).host; } catch { return res.status(403).send('Bad origin'); }
  if (host !== req.headers.host) return res.status(403).send('Cross-site request blocked');
  next();
}

// Simple in-memory login throttle: 5 failures per username+IP per 15 minutes.
export function loginLimiter({ max = 5, windowMs = 15 * 60000 } = {}) {
  const hits = new Map();
  return {
    blocked(key, now = Date.now()) {
      const h = hits.get(key);
      if (!h || h.until < now) { hits.delete(key); return false; }
      return h.count >= max;
    },
    fail(key, now = Date.now()) {
      const h = hits.get(key);
      if (!h || h.until < now) hits.set(key, { count: 1, until: now + windowMs });
      else h.count += 1;
    },
    reset(key) { hits.delete(key); },
  };
}
