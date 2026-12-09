import { ObjectId } from 'mongodb';

// Parses a route id; returns null (caller sends 404) when it is not a valid ObjectId.
export function oid(s) {
  return ObjectId.isValid(s) && String(new ObjectId(s)) === s ? new ObjectId(s) : null;
}

export function notFound(res) {
  return res.status(404).render('error', { message: res.locals.t('notFound') });
}

// Only allows redirects to a path on this site.
export function safeLocalPath(url, host) {
  try {
    const u = new URL(url, `http://${host}`);
    if (u.host !== host) return '/';
    return u.pathname.startsWith('/') && !u.pathname.startsWith('//') ? u.pathname + u.search : '/';
  } catch { return '/'; }
}

export function escapeRegex(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}
