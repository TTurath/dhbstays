// node --test scripts/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, statSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const script = join(dirname(fileURLToPath(import.meta.url)), 'setup-freellmapi.sh');

function run(dir, ...args) {
  return execFileSync('bash', [script, ...args], {
    env: { ...process.env, FREELLMAPI_DIR: dir },
    encoding: 'utf8',
  });
}

const readEnv = (dir) => readFileSync(join(dir, '.env'), 'utf8');

test('env-only writes a private .env with a key, localhost bind and Wrapped off', () => {
  const dir = join(mkdtempSync(join(tmpdir(), 'freellmapi-')), 'install');
  run(dir, 'env-only');
  const env = readEnv(dir);
  assert.match(env, /^ENCRYPTION_KEY=[0-9a-f]{64}$/m);
  assert.match(env, /^HOST_BIND=127\.0\.0\.1$/m);
  assert.match(env, /^WRAPPED_ENABLED=false$/m);
  assert.equal(statSync(join(dir, '.env')).mode & 0o777, 0o600);
});

test('a second run keeps the key and forces unsafe settings back', () => {
  const dir = join(mkdtempSync(join(tmpdir(), 'freellmapi-')), 'install');
  run(dir, 'env-only');
  const key = readEnv(dir).match(/^ENCRYPTION_KEY=(.*)$/m)[1];
  writeFileSync(join(dir, '.env'), readEnv(dir) + 'HOST_BIND=0.0.0.0\nWRAPPED_ENABLED=true\nPROXY_RATE_LIMIT_RPM=60\n');
  run(dir, 'env-only');
  const env = readEnv(dir);
  assert.equal(env.match(/^ENCRYPTION_KEY=(.*)$/m)[1], key);
  assert.deepEqual(env.match(/^HOST_BIND=.*$/gm), ['HOST_BIND=127.0.0.1']);
  assert.deepEqual(env.match(/^WRAPPED_ENABLED=.*$/gm), ['WRAPPED_ENABLED=false']);
  assert.match(env, /^PROXY_RATE_LIMIT_RPM=60$/m);
});

test('a placeholder key is replaced with a real one', () => {
  const dir = mkdtempSync(join(tmpdir(), 'freellmapi-'));
  writeFileSync(join(dir, '.env'), 'ENCRYPTION_KEY=your-64-char-hex-key-here\n');
  run(dir, 'env-only');
  const keys = readEnv(dir).match(/^ENCRYPTION_KEY=.*$/gm);
  assert.equal(keys.length, 1);
  assert.match(keys[0], /^ENCRYPTION_KEY=[0-9a-f]{64}$/);
});

test('unknown commands fail', () => {
  const dir = mkdtempSync(join(tmpdir(), 'freellmapi-'));
  assert.throws(() => run(dir, 'deploy'));
});
