// Creates (or resets) an admin account.
// Usage: ADMIN_USERNAME=owner ADMIN_PASSWORD='at-least-10-chars' npm run create-admin
// On Heroku: heroku run -a <app> "ADMIN_USERNAME=owner ADMIN_PASSWORD='...' npm run create-admin"
// The password is read from the environment so it never appears in shell history of the repo.
import { loadConfig } from '../src/config.js';
import { connect } from '../src/db.js';
import { hashPassword, validatePassword } from '../src/auth.js';

const username = String(process.env.ADMIN_USERNAME || '').trim().toLowerCase();
const password = String(process.env.ADMIN_PASSWORD || '');
if (!/^[a-z0-9._-]{3,40}$/.test(username)) {
  console.error('Set ADMIN_USERNAME (3-40 lowercase letters, digits, . _ -).');
  process.exit(1);
}
if (!validatePassword(password)) {
  console.error('Set ADMIN_PASSWORD (at least 10 characters).');
  process.exit(1);
}

const config = loadConfig();
const { client, db } = await connect(config);
try {
  const now = new Date();
  const result = await db.collection('users').updateOne(
    { username },
    {
      $set: { role: 'admin', active: true, passwordHash: await hashPassword(password), updatedAt: now },
      $setOnInsert: { username, displayName: username, createdAt: now },
      $inc: { tokenVersion: 1 },
    },
    { upsert: true },
  );
  console.log(result.upsertedCount ? `Created admin "${username}".` : `Reset admin "${username}" (old sessions logged out).`);
} finally {
  await client.close();
}
