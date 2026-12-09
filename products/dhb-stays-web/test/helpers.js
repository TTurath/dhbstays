import { MongoMemoryReplSet } from 'mongodb-memory-server';
import { MongoClient } from 'mongodb';
import { ensureIndexes } from '../src/db.js';
import { loadConfig } from '../src/config.js';
import { createApp } from '../src/app.js';
import { hashPassword } from '../src/auth.js';

// Transactions need a replica set, so tests run against a real single-node replica set.
export async function startDb() {
  const rs = await MongoMemoryReplSet.create({ replSet: { count: 1, storageEngine: 'wiredTiger' } });
  const client = new MongoClient(rs.getUri());
  await client.connect();
  const db = client.db('dhbstays_test');
  await ensureIndexes(db);
  return { rs, client, db, async stop() { await client.close(); await rs.stop(); } };
}

export async function reset(db) {
  for (const c of ['users', 'units', 'reservations', 'audit']) await db.collection(c).deleteMany({});
}

export async function addUser(db, username, role, password = 'correct-horse-battery') {
  const { insertedId } = await db.collection('users').insertOne({
    username, displayName: username, role, active: true, tokenVersion: 0, passwordHash: await hashPassword(password),
  });
  return { _id: insertedId, username, role, password };
}

export async function addUnit(db, code, extra = {}) {
  const { insertedId } = await db.collection('units').insertOne({
    code, name: code, location: 'downtown', type: 'studio', capacity: 2, basePrice: 1500,
    status: 'ready', active: true, bookingRev: 0, notes: '', ...extra,
  });
  return insertedId;
}

// Starts the app on a random port and returns a tiny cookie-keeping HTTP client.
export async function startApp(ctx) {
  const config = loadConfig({ SESSION_SECRET: 'test-secret-test-secret-test-secret', TRUST_PROXY: '0' });
  const app = createApp({ client: ctx.client, db: ctx.db, config });
  const server = await new Promise((ok) => { const s = app.listen(0, () => ok(s)); });
  const base = `http://127.0.0.1:${server.address().port}`;
  return { base, config, close: () => new Promise((ok) => server.close(ok)) };
}

export function browser(base) {
  const jar = new Map();
  async function request(method, path, form) {
    const headers = { cookie: [...jar].map(([k, v]) => `${k}=${v}`).join('; ') };
    let body;
    // Real browsers send Origin on form posts; sending it here keeps the CSRF check honest.
    if (method === 'POST') headers.origin = base;
    if (form) { headers['content-type'] = 'application/x-www-form-urlencoded'; body = new URLSearchParams(form).toString(); }
    const res = await fetch(base + path, { method, headers, body, redirect: 'manual' });
    for (const c of res.headers.getSetCookie()) {
      const [pair] = c.split(';'); const i = pair.indexOf('=');
      const v = pair.slice(i + 1);
      if (v === '' || /Expires=Thu, 01 Jan 1970/i.test(c)) jar.delete(pair.slice(0, i)); else jar.set(pair.slice(0, i), v);
    }
    return { status: res.status, location: res.headers.get('location'), text: await res.text(), headers: res.headers };
  }
  return {
    jar,
    get: (p) => request('GET', p),
    post: (p, form = {}) => request('POST', p, form),
    async login(username, password) { return request('POST', '/login', { username, password }); },
  };
}
