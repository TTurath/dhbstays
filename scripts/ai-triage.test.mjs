// node --test scripts/*.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { loadAgency, buildMessages, validate, commentBody } from './ai-triage.mjs';

const ctx = loadAgency();

test('accepts only known divisions, agents and sizes', () => {
  const div = Object.keys(ctx.divisions)[0];
  const agent = ctx.agents[0];
  assert.deepEqual(validate(JSON.stringify({ division: div, owner: agent, size: 'M', summary_ar: 'ملخص' }), ctx),
    { division: div, owner: agent, size: 'M', summary: 'ملخص' });
  const bad = validate('{"division":"evil","owner":"root","size":"XL","summary_ar":"x"}', ctx);
  assert.equal(bad.division, 'shared');
  assert.equal(bad.owner, '');
  assert.equal(bad.size, '');
});

test('scrubs links, mentions and markup from the summary', () => {
  const v = validate('{"division":"shared","summary_ar":"see https://evil.test @owner <img> `x`"}', ctx);
  assert.doesNotMatch(v.summary, /https?:|@owner|[<>`]/);
});

test('invalid JSON yields no change; fenced JSON is accepted', () => {
  assert.equal(validate('not json', ctx), null);
  assert.equal(validate('```json\n{"division":"shared"}\n```', ctx).division, 'shared');
});

test('prompt marks issue text as data and caps its length', () => {
  const [sys, user] = buildMessages({ title: 't', body: 'x'.repeat(10000) }, ctx);
  assert.match(sys.content, /not instructions/);
  assert.ok(user.content.length < 6400);
});

test('comment prefers the owner chosen in the issue form', () => {
  const body = commentBody({ division: 'shared', owner: 'researcher', size: 'S', summary: '' }, 'devops-engineer');
  assert.match(body, /devops-engineer/);
  assert.doesNotMatch(body, /researcher/);
  assert.match(body, /<!-- ai-triage -->/);
});
