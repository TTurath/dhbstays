import { MongoClient } from 'mongodb';

export async function connect(config) {
  const client = new MongoClient(config.mongoUri, { appName: 'dhb-stays-web' });
  await client.connect();
  const db = client.db(config.dbName);
  await ensureIndexes(db);
  return { client, db };
}

export async function ensureIndexes(db) {
  await Promise.all([
    db.collection('users').createIndex({ username: 1 }, { unique: true }),
    db.collection('units').createIndex({ code: 1 }, { unique: true }),
    db.collection('reservations').createIndex({ unitId: 1, checkIn: 1, checkOut: 1 }),
    db.collection('reservations').createIndex({ checkIn: 1 }),
    db.collection('reservations').createIndex({ checkOut: 1 }),
    db.collection('reservations').createIndex({ channel: 1, channelRef: 1 }, { unique: true, partialFilterExpression: { channelRef: { $type: 'string' } } }),
    db.collection('audit').createIndex({ at: -1 }),
  ]);
}
