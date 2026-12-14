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

// Availability page: the pure logic between /*AVCORE*/ markers in Pages/availability_tpl.html.
function loadAvCore() {
  const tpl = readFileSync(join(ROOT, 'Website/Pages/availability_tpl.html'), 'utf8');
  const core = tpl.slice(tpl.indexOf('/*AVCORE*/'), tpl.indexOf('/*/AVCORE*/'));
  assert.ok(core.length > 100, 'AVCORE block not found');
  return new Function(core + '\nreturn {makeAV, groupsOf, countGroups, dkey, parseD};')();
}

test('availability: Kwentra wins where it covers a night, website calendar otherwise, else unknown', () => {
  const { makeAV, parseD } = loadAvCore();
  const av = makeAV({
    units: { 'G-102': [['2027-01-02', '2027-01-02']], 'G-103': [['2027-01-01', '2027-01-03']] },
    kw: { 'G-103': { c: [['2027-01-01', '2027-01-31']], b: [] }, 'G-104': { c: [['2027-01-01', '2027-01-31']], b: [['2027-01-03', '2027-01-03']] } },
  });
  const a = parseD('2027-01-01'), b = parseD('2027-01-03'); // nights of 1 and 2 Jan
  assert.equal(av.status('G-102', a, b), 'booked'); // website calendar books 2 Jan
  assert.equal(av.status('G-103', a, b), 'free'); // Kwentra says free, overrides website calendar
  assert.equal(av.status('G-104', a, b), 'free'); // booked night 3 Jan is the check-out day, not a night
  assert.equal(av.status('G-104', a, parseD('2027-01-04')), 'booked');
  assert.equal(av.status('B-307', a, b), 'unknown'); // no data at all
});

test('availability: groups cover all 44 units and split luxury studios only when balcony codes are set', () => {
  const { groupsOf } = loadAvCore();
  const units = JSON.parse(readFileSync(join(ROOT, 'Website/Downtown Page/units.json'), 'utf8'));
  const one = groupsOf(units, []);
  assert.deepEqual(one.map((g) => g.id), ['studio', 'lux', '1br', '2br']);
  assert.equal(one.reduce((n, g) => n + g.units.length, 0), units.length);
  const two = groupsOf(units, ['B-307', 'B-308']);
  assert.deepEqual(two.map((g) => [g.id, g.units.length]), [['studio', 11], ['luxB', 2], ['luxN', 9], ['1br', 16], ['2br', 6]]);
});

test('availability: counts free, booked and unknown units per group', () => {
  const { makeAV, groupsOf, countGroups, parseD } = loadAvCore();
  const units = [['G-102', 'studio'], ['G-103', 'studio'], ['G-302', 'studio']];
  const av = makeAV({ units: { 'G-102': [] }, kw: { 'G-103': { c: [['2027-01-01', '2027-01-09']], b: [['2027-01-01', '2027-01-01']] } } });
  const [r] = countGroups(groupsOf(units, []), av, parseD('2027-01-01'), parseD('2027-01-02'));
  assert.deepEqual([r.free, r.booked, r.unknown], [['G-102'], ['G-103'], ['G-302']]);
});

test('availability: Kwentra booking link carries the dates in its DD-MM-YYYY format and our company id', () => {
  const core = readFileSync(join(ROOT, 'Website/Pages/availability_tpl.html'), 'utf8');
  const block = core.slice(core.indexOf('/*AVCORE*/'), core.indexOf('/*/AVCORE*/'));
  const { obLink, parseD } = new Function(block + '\nreturn {obLink, parseD};')();
  const u = obLink(parseD('2027-01-05'), parseD('2027-01-08'), 'ar');
  assert.ok(u.startsWith('https://manage.kwentra.com/reservation/online/#/filter?'));
  const q = new URLSearchParams(u.split('?')[1]);
  assert.equal(q.get('arrival'), '05-01-2027');
  assert.equal(q.get('departure'), '08-01-2027');
  assert.equal(q.get('company'), '323');
  assert.equal(q.get('lang'), 'ar');
  assert.equal(JSON.parse(q.get('rooms_info'))[0].adults, 1);
});
