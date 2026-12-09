import express from 'express';
import helmet from 'helmet';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { translator } from './i18n.js';
import { sessionMiddleware, sameOriginGuard } from './auth.js';
import authRoutes from './routes/auth.js';
import dashboardRoutes from './routes/dashboard.js';
import unitRoutes from './routes/units.js';
import reservationRoutes from './routes/reservations.js';
import userRoutes from './routes/users.js';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

export function createApp({ client, db, config }) {
  const app = express();
  const ctx = { client, db, config };

  app.disable('x-powered-by');
  app.set('trust proxy', config.trustProxy);
  app.set('view engine', 'ejs');
  app.set('views', join(root, 'views'));

  app.use(helmet({
    // "same-origin" (not helmet's default "no-referrer"): with no-referrer, browsers send
    // "Origin: null" on our own form posts and sameOriginGuard would block every login.
    referrerPolicy: { policy: 'same-origin' },
    contentSecurityPolicy: {
      directives: { upgradeInsecureRequests: config.production ? [] : null },
    },
  }));
  app.use('/static', express.static(join(root, 'public'), { maxAge: config.production ? '7d' : 0 }));
  app.use(express.urlencoded({ extended: false, limit: '50kb' }));

  // Health check for the host (no database details exposed).
  app.get('/health', async (req, res) => {
    try { await db.command({ ping: 1 }); res.json({ ok: true }); }
    catch { res.status(503).json({ ok: false }); }
  });

  app.use(sessionMiddleware(db, config));
  app.use((req, res, next) => {
    const lang = req.cookies.lang === 'en' || req.cookies.lang === 'ar' ? req.cookies.lang : config.defaultLang;
    res.locals.lang = lang;
    res.locals.dir = lang === 'ar' ? 'rtl' : 'ltr';
    res.locals.t = translator(lang);
    res.locals.path = req.path;
    res.locals.saved = req.query.saved === '1';
    res.locals.can = (...roles) => !!req.user && roles.includes(req.user.role);
    next();
  });
  app.use(sameOriginGuard);

  app.use(authRoutes(ctx));
  app.use(dashboardRoutes(ctx));
  app.use(unitRoutes(ctx));
  app.use(reservationRoutes(ctx));
  app.use(userRoutes(ctx));

  app.use((req, res) => res.status(404).render('error', { message: res.locals.t('notFound') }));
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    console.error(err);
    const t = res.locals.t || translator(config.defaultLang);
    res.status(500).render('error', { message: t('serverError') });
  });
  return app;
}
