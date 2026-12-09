// Reads configuration from environment variables. Fails fast on unsafe production setups.
export function loadConfig(env = process.env) {
  const production = env.NODE_ENV === 'production';
  const sessionSecret = env.SESSION_SECRET || (production ? '' : 'dev-only-insecure-secret-change-me');
  if (production && sessionSecret.length < 32) {
    throw new Error('SESSION_SECRET must be set to at least 32 random characters in production');
  }
  if (production && !env.MONGODB_URI) {
    throw new Error('MONGODB_URI must be set in production');
  }
  return {
    production,
    port: Number(env.PORT) || 3000,
    mongoUri: env.MONGODB_URI || 'mongodb://127.0.0.1:27017',
    dbName: env.MONGODB_DB || 'dhbstays',
    sessionSecret,
    sessionDays: Number(env.SESSION_DAYS) || 7,
    // Hops of trusted proxies in front of the app (Cloudflare + Heroku router = 2).
    trustProxy: env.TRUST_PROXY === undefined ? 1 : Number(env.TRUST_PROXY),
    defaultLang: env.DEFAULT_LANG === 'en' ? 'en' : 'ar',
    timezone: env.TZ_NAME || 'Africa/Cairo',
  };
}
