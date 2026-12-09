import { Router } from 'express';
import { verifyPassword, makeSessionToken, setSessionCookie, clearSessionCookie, loginLimiter } from '../auth.js';
import { audit } from '../domain/audit.js';
import { clean } from '../domain/text.js';
import { safeLocalPath } from './util.js';

export default function authRoutes({ db, config }) {
  const r = Router();
  const limiter = loginLimiter();

  r.get('/login', (req, res) => {
    if (req.user) return res.redirect(303, '/');
    res.render('login', { error: null, username: '' });
  });

  r.post('/login', async (req, res) => {
    const username = clean(req.body.username, 60).toLowerCase();
    const password = String(req.body.password || '');
    const key = `${username}|${req.ip}`;
    const t = res.locals.t;
    if (limiter.blocked(key)) {
      return res.status(429).render('login', { error: t('tooManyAttempts'), username });
    }
    const user = username ? await db.collection('users').findOne({ username, active: true }) : null;
    const ok = user ? await verifyPassword(password, user.passwordHash) : false;
    if (!ok) {
      limiter.fail(key);
      return res.status(401).render('login', { error: t('badLogin'), username });
    }
    limiter.reset(key);
    setSessionCookie(res, makeSessionToken(user._id, config.sessionSecret, config.sessionDays, { version: user.tokenVersion ?? 0 }), config);
    await db.collection('users').updateOne({ _id: user._id }, { $set: { lastLoginAt: new Date() } });
    await audit(db, user, 'login', 'user', user._id);
    res.redirect(303, '/');
  });

  r.post('/logout', (req, res) => {
    clearSessionCookie(res, config);
    res.redirect(303, '/login');
  });

  r.get('/lang/:lang', (req, res) => {
    const lang = req.params.lang === 'en' ? 'en' : 'ar';
    res.cookie('lang', lang, { maxAge: 365 * 86400000, sameSite: 'lax', secure: config.production, path: '/' });
    res.redirect(303, safeLocalPath(req.get('referer') || '/', req.get('host')));
  });

  return r;
}
