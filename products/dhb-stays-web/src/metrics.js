// Business metrics for Datadog. Tracing is switched on from outside the app with
// NODE_OPTIONS="--import dd-trace/initialize.mjs" (see docs/DATADOG.md); when it is off,
// every call here is a no-op, so the app runs the same with or without Datadog.
let statsd = null;

export async function initMetrics(env = process.env) {
  const enabled = String(env.NODE_OPTIONS || '').includes('dd-trace') || env.DD_TRACE_ENABLED === 'true';
  if (!enabled) return false;
  try {
    const { default: tracer } = await import('dd-trace');
    statsd = tracer.dogstatsd || null;
  } catch {
    statsd = null;
  }
  return !!statsd;
}

// Counts an event, e.g. count('reservation.created', { channel: 'airbnb' }).
// Tags must never contain personal data (guest names, phones).
export function count(name, tags = {}) {
  try { statsd?.increment(`dhb.${name}`, 1, tags); } catch { /* metrics must never break a request */ }
}
