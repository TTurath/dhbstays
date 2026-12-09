import { test, before, after, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { startDb, reset, addUser, addUnit, startApp, browser } from './helpers.js';

let ctx; let app; let admin; let unitId;
before(async () => { ctx = await startDb(); app = await startApp(ctx); });
after(async () => { await app.close(); await ctx.stop(); });
beforeEach(async () => {
  await reset(ctx.db);
  admin = await addUser(ctx.db, 'owner', 'admin');
  unitId = await addUnit(ctx.db, 'NL-1', { location: 'nile' });
});

async function loggedIn(u) {
  const b = browser(app.base);
  const res = await b.login(u.username, u.password);
  assert.equal(res.status, 303, 'login should redirect');
  return b;
}

test('health check and login page work without a session', async () => {
  const b = browser(app.base);
  assert.equal((await b.get('/health')).status, 200);
  assert.equal((await b.get('/')).location, '/login');
  const page = await b.get('/login');
  assert.match(page.text, /dir="rtl"/);
  assert.match(page.headers.get('content-security-policy'), /default-src 'self'/);
  // Regression: "no-referrer" makes browsers send Origin: null on form posts, which blocked all logins.
  assert.equal(page.headers.get('referrer-policy'), 'same-origin');
});

test('wrong password is refused and throttled after 5 tries', async () => {
  // Its own account: the throttle is per app instance, and other tests log in as "owner".
  const victim = await addUser(ctx.db, 'victim', 'viewer');
  const b = browser(app.base);
  for (let i = 0; i < 5; i++) assert.equal((await b.login('victim', 'nope-nope-nope')).status, 401);
  assert.equal((await b.login('victim', victim.password)).status, 429, 'even the right password is refused while throttled');
});

test('admin books a stay end to end; overlap shows an error, not a crash', async () => {
  const b = await loggedIn(admin);
  const form = { unitId: String(unitId), guestName: '<script>alert(1)</script>', phone: '01012345678', checkIn: '2027-02-01', checkOut: '2027-02-04', channel: 'booking', status: 'confirmed', adults: '2', children: '0', total: '6000', paid: '1000' };
  const created = await b.post('/reservations', form);
  assert.equal(created.status, 303);
  const show = await b.get(created.location);
  assert.ok(show.text.includes('&lt;script&gt;alert(1)&lt;/script&gt;'), 'guest name must be HTML-escaped');
  assert.ok(!show.text.includes('<script>alert(1)'));
  assert.match(show.text, /\+201012345678/);
  assert.match(show.text, /5,000/);

  const clash = await b.post('/reservations', { ...form, checkIn: '2027-02-03', checkOut: '2027-02-05' });
  assert.equal(clash.status, 422);
  assert.match(clash.text, /الوحدة محجوزة في هذه الفترة/);

  const id = created.location.split('/')[2].split('?')[0];
  assert.equal((await b.post(`/reservations/${id}/status`, { to: 'checked_out' })).location, `/reservations/${id}?error=transition`);
  assert.equal((await b.post(`/reservations/${id}/status`, { to: 'checked_in' })).status, 303);
  assert.equal((await b.post(`/reservations/${id}/status`, { to: 'checked_out' })).status, 303);
  const hk = await b.get('/housekeeping');
  assert.match(hk.text, /تحتاج تنظيف/);

  const list = await b.get('/reservations?q=0101234');
  assert.match(list.text, /NL-1/);
});

test('roles: housekeeping cannot see reservations or users; viewer cannot write', async () => {
  const hk = await loggedIn(await addUser(ctx.db, 'cleaner', 'housekeeping'));
  assert.equal((await hk.get('/reservations')).status, 403);
  assert.equal((await hk.get('/users')).status, 403);
  assert.equal((await hk.post(`/units/${unitId}/status`, { status: 'dirty' })).status, 303);
  const v = await loggedIn(await addUser(ctx.db, 'watcher', 'viewer'));
  assert.equal((await v.get('/reservations')).status, 200);
  assert.equal((await v.post('/reservations', {})).status, 403);
  assert.equal((await v.post('/units', { code: 'X' })).status, 403);
});

test('cross-site form posts are blocked', async () => {
  const b = await loggedIn(admin);
  const cookie = [...b.jar].map(([k, v]) => `${k}=${v}`).join('; ');
  const res = await fetch(`${app.base}/units`, {
    method: 'POST', redirect: 'manual',
    headers: { cookie, origin: 'https://evil.example', 'content-type': 'application/x-www-form-urlencoded' },
    body: 'code=EVIL&name=x&location=nile&type=studio&capacity=2',
  });
  assert.equal(res.status, 403);
  assert.equal(await ctx.db.collection('units').countDocuments({ code: 'EVIL' }), 0);
});

test('users: create, deactivate (logs them out), password reset (logs them out), no self-lockout', async () => {
  const b = await loggedIn(admin);
  assert.equal((await b.post('/users', { username: 'Sara', displayName: 'Sara', role: 'front_office', password: 'short' })).status, 422);
  assert.equal((await b.post('/users', { username: 'sara', displayName: 'Sara', role: 'front_office', password: 'long-enough-pass' })).status, 303);
  const sara = await ctx.db.collection('users').findOne({ username: 'sara' });
  const s = await loggedIn({ username: 'sara', password: 'long-enough-pass' });
  assert.equal((await s.get('/reservations')).status, 200);

  await b.post(`/users/${sara._id}`, { displayName: 'Sara', role: 'front_office', active: 'on', password: 'brand-new-password' });
  assert.equal((await s.get('/reservations')).location, '/login', 'old session must end after a password reset');
  const s2 = await loggedIn({ username: 'sara', password: 'brand-new-password' });
  await b.post(`/users/${sara._id}`, { displayName: 'Sara', role: 'front_office' });
  assert.equal((await s2.get('/reservations')).location, '/login', 'deactivated user must be logged out');

  const self = await b.post(`/users/${admin._id}`, { displayName: 'Owner', role: 'viewer', active: 'on' });
  assert.equal(self.status, 422);
  assert.equal((await ctx.db.collection('users').findOne({ _id: admin._id })).role, 'admin');
});

test('language switch to English and back', async () => {
  const b = await loggedIn(admin);
  await b.get('/lang/en');
  const page = await b.get('/');
  assert.match(page.text, /dir="ltr"/);
  assert.match(page.text, /Occupancy today/);
});

test('dashboard counts today\'s arrivals and occupancy', async () => {
  const b = await loggedIn(admin);
  const { todayIn, addDays } = await import('../src/domain/dates.js');
  const today = todayIn('Africa/Cairo');
  await b.post('/reservations', { unitId: String(unitId), guestName: 'Arriving', checkIn: today, checkOut: addDays(today, 2), channel: 'website', status: 'confirmed', adults: '1' });
  const page = await b.get('/');
  assert.match(page.text, /Arriving/);
  assert.match(page.text, /100%/);
});
