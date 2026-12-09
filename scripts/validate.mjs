#!/usr/bin/env node
// Validates the agency setup: agents, skills, agency.json, settings, Apps Script syntax.
// Usage: node scripts/validate.mjs   (no dependencies; exits 1 on any error)
import { readFileSync, readdirSync, existsSync, statSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { join, basename, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import { execFileSync } from 'node:child_process';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const errors = [];
const fail = (msg) => errors.push(msg);
const rel = (p) => p.slice(root.length + 1);

const MODELS = new Set(['sonnet', 'opus', 'haiku', 'fable', 'inherit']);
const COLORS = new Set(['red', 'blue', 'green', 'yellow', 'purple', 'orange', 'pink', 'cyan']);
const KNOWN_TOOLS = new Set([
  'Read', 'Write', 'Edit', 'Grep', 'Glob', 'Bash', 'WebSearch', 'WebFetch',
  'NotebookEdit', 'TodoWrite', 'Skill', 'Agent',
]);

// Minimal frontmatter parser: flat `key: value` lines between --- fences.
function frontmatter(file) {
  const text = readFileSync(file, 'utf8');
  const m = text.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  if (!m) { fail(`${rel(file)}: missing --- frontmatter --- block`); return null; }
  const data = {};
  for (const line of m[1].split('\n')) {
    if (!line.trim()) continue;
    const kv = line.match(/^([A-Za-z][\w-]*):\s*(.*)$/);
    if (!kv) { fail(`${rel(file)}: cannot parse frontmatter line "${line}"`); continue; }
    data[kv[1]] = kv[2].replace(/^"(.*)"$/, '$1');
  }
  return { data, body: m[2] };
}

function readJson(file) {
  try { return JSON.parse(readFileSync(file, 'utf8')); }
  catch (e) { fail(`${rel(file)}: invalid JSON (${e.message})`); return null; }
}

// ---- agents ----
const agentsDir = join(root, '.claude/agents');
const agentNames = new Set();
for (const f of readdirSync(agentsDir).filter((f) => f.endsWith('.md'))) {
  const file = join(agentsDir, f);
  const fm = frontmatter(file);
  if (!fm) continue;
  const { data, body } = fm;
  if (!data.name) fail(`${rel(file)}: missing name`);
  else if (data.name !== basename(f, '.md')) fail(`${rel(file)}: name "${data.name}" must match the file name`);
  else if (agentNames.has(data.name)) fail(`${rel(file)}: duplicate agent name ${data.name}`);
  else agentNames.add(data.name);
  if (!data.description || data.description.length < 40) fail(`${rel(file)}: description missing or too short to route work`);
  if (data.model && !MODELS.has(data.model) && !/^claude-[a-z0-9-]+$/.test(data.model)) fail(`${rel(file)}: unknown model "${data.model}"`);
  if (data.color && !COLORS.has(data.color)) fail(`${rel(file)}: unknown color "${data.color}"`);
  if (data.tools) {
    for (const t of data.tools.split(',').map((s) => s.trim()).filter(Boolean)) {
      if (!KNOWN_TOOLS.has(t) && !t.startsWith('mcp__')) fail(`${rel(file)}: unknown tool "${t}"`);
    }
  }
  if (data.isolation && data.isolation !== 'worktree') fail(`${rel(file)}: isolation must be "worktree"`);
  if (data.memory && !['user', 'project', 'local'].includes(data.memory)) fail(`${rel(file)}: bad memory scope`);
  if (body.trim().length < 200) fail(`${rel(file)}: system prompt is too short`);
}

// ---- skills ----
const skillsDir = join(root, '.claude/skills');
const skillNames = new Set();
for (const d of readdirSync(skillsDir)) {
  const dir = join(skillsDir, d);
  if (!statSync(dir).isDirectory()) continue;
  const file = join(dir, 'SKILL.md');
  if (!existsSync(file)) { fail(`${rel(dir)}: missing SKILL.md`); continue; }
  const fm = frontmatter(file);
  if (!fm) continue;
  if (fm.data.name !== d) fail(`${rel(file)}: name must be "${d}"`);
  if (!fm.data.description) fail(`${rel(file)}: missing description`);
  skillNames.add(d);
  // Every agent a skill names in backticks must exist.
  for (const [, ref] of fm.body.matchAll(/`([a-z]+(?:-[a-z]+)+)`/g)) {
    if (/-(engineer|auditor|reviewer|manager|strategist|architect|designer|marketer|analyst|success|coach|office|admin|keeper|ops)$/.test(ref) && !agentNames.has(ref)) {
      fail(`${rel(file)}: refers to unknown agent "${ref}"`);
    }
  }
}

// ---- agency.json ----
const agency = readJson(join(root, 'agency.json'));
if (agency) {
  const roster = Object.values(agency.departments || {}).flat();
  const seen = new Set();
  for (const a of roster) {
    if (seen.has(a)) fail(`agency.json: ${a} is listed in two departments`);
    seen.add(a);
    if (!agentNames.has(a)) fail(`agency.json: roster lists "${a}" but .claude/agents/${a}.md does not exist`);
  }
  for (const a of agentNames) if (!seen.has(a)) fail(`agency.json: agent "${a}" is not in any department`);
  for (const w of agency.workflows || []) if (!skillNames.has(w)) fail(`agency.json: workflow "${w}" has no skill`);
  for (const p of agency.projects || []) {
    if (!existsSync(join(root, 'projects', p.slug))) fail(`agency.json: project folder projects/${p.slug} missing`);
    if (p.product && !existsSync(join(root, p.product))) fail(`agency.json: product path ${p.product} missing`);
  }
}

// ---- settings ----
const settings = readJson(join(root, '.claude/settings.json'));
if (settings) {
  const markets = new Set(Object.keys(settings.extraKnownMarketplaces || {}));
  for (const id of Object.keys(settings.enabledPlugins || {})) {
    const [, market] = id.split('@');
    if (!market) fail(`settings.json: plugin "${id}" must be name@marketplace`);
    else if (!markets.has(market)) fail(`settings.json: plugin "${id}" uses unregistered marketplace "${market}"`);
  }
}

// ---- Apps Script syntax ----
const gsFiles = [];
const walk = (dir) => {
  for (const f of readdirSync(dir)) {
    if (f === 'node_modules' || f.startsWith('.')) continue;
    const p = join(dir, f);
    if (statSync(p).isDirectory()) walk(p);
    else if (f.endsWith('.gs')) gsFiles.push(p);
  }
};
walk(join(root, 'products'));
const tmp = mkdtempSync(join(tmpdir(), 'gs-check-'));
try {
  for (const gs of gsFiles) {
    const js = join(tmp, basename(gs) + '.js');
    writeFileSync(js, readFileSync(gs));
    try { execFileSync(process.execPath, ['--check', js], { stdio: 'pipe' }); }
    catch (e) { fail(`${rel(gs)}: syntax error\n${String(e.stderr).trim()}`); }
  }
} finally { rmSync(tmp, { recursive: true, force: true }); }

// ---- report ----
console.log(`agents: ${agentNames.size}, skills: ${skillNames.size}, apps-script files: ${gsFiles.length}`);
if (errors.length) {
  console.error(`\n${errors.length} problem(s):\n- ${errors.join('\n- ')}`);
  process.exit(1);
}
console.log('OK — agency setup is valid');
