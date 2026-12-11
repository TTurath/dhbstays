// Checks products/dhb-desk: every Python script compiles, every PHP snippet parses,
// and no data files (rates, reports, quotes, guest scans) slip into this public repo.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync, writeFileSync, mkdtempSync, statSync } from 'node:fs';
import { join, extname, relative } from 'node:path';
import { tmpdir } from 'node:os';
import { spawnSync } from 'node:child_process';

const ROOT = new URL('../products/dhb-desk/', import.meta.url).pathname;

function walk(dir) {
  return readdirSync(dir).flatMap((name) => {
    const p = join(dir, name);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
}

const files = walk(ROOT);
const has = (bin) => spawnSync(bin, ['--version']).status === 0;

// Code, templates and docs only. Anything else is treated as data and must stay out of git.
const ALLOWED = new Set(['.py', '.php', '.html', '.md']);
const ALLOWED_JSON = new Set(['Website/Downtown Page/units.json', 'Weekly Calendar/config.example.json']);

test('dhb-desk holds code, templates and docs only', () => {
  const data = files
    .map((f) => relative(ROOT, f))
    .filter((f) => !ALLOWED.has(extname(f)) && !ALLOWED_JSON.has(f));
  assert.deepEqual(data, []);
});

test('example config has no real booking references', () => {
  const cfg = JSON.parse(readFileSync(join(ROOT, 'Weekly Calendar/config.example.json'), 'utf8'));
  assert.deepEqual(Object.keys(cfg.cm_skip_refs), ['0000000000000000']);
});

test('python scripts compile', { skip: !has('python3') && 'python3 not installed' }, () => {
  const py = files.filter((f) => f.endsWith('.py'));
  assert.ok(py.length > 0);
  const out = mkdtempSync(join(tmpdir(), 'dhb-pyc-'));
  for (const f of py) {
    const r = spawnSync('python3', ['-I', '-c', 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)', f, join(out, 'x.pyc')]);
    assert.equal(r.status, 0, `${relative(ROOT, f)}: ${r.stderr}`);
  }
});

test('php snippets parse', { skip: !has('php') && 'php not installed' }, () => {
  const php = files.filter((f) => f.endsWith('.php'));
  assert.ok(php.length > 0);
  const dir = mkdtempSync(join(tmpdir(), 'dhb-php-'));
  for (const f of php) {
    let src = readFileSync(f, 'utf8');
    // WPCode snippets are stored without the opening tag.
    if (!src.trimStart().startsWith('<?php')) src = '<?php\n' + src;
    const tmp = join(dir, 'snippet.php');
    writeFileSync(tmp, src);
    const r = spawnSync('php', ['-l', tmp]);
    assert.equal(r.status, 0, `${relative(ROOT, f)}: ${r.stdout}${r.stderr}`);
  }
});
