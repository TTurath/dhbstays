import { loadConfig } from './config.js';
import { connect } from './db.js';
import { createApp } from './app.js';
import { initMetrics } from './metrics.js';

const config = loadConfig();
const datadog = await initMetrics();
const { client, db } = await connect(config);
const app = createApp({ client, db, config });

const server = app.listen(config.port, () => {
  console.log(`dhb-stays-web listening on :${config.port} (${config.production ? 'production' : 'development'}, datadog ${datadog ? 'on' : 'off'})`);
});

// Heroku sends SIGTERM on restarts/deploys: finish in-flight requests, then close Mongo.
for (const sig of ['SIGTERM', 'SIGINT']) {
  process.once(sig, () => {
    server.close(async () => {
      await client.close();
      process.exit(0);
    });
    setTimeout(() => process.exit(1), 10_000).unref();
  });
}
