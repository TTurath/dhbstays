export async function audit(db, user, action, entity, entityId, details = {}, session) {
  await db.collection('audit').insertOne({
    at: new Date(),
    userId: user?._id ?? null,
    username: user?.username ?? 'system',
    action, entity, entityId: entityId ?? null, details,
  }, { session });
}
