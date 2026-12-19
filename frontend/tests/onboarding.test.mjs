// When the projects home opens the first-run page; skipping is the server's `dismissed` flag (ISS-0130).
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { markShownThisSession, shouldOpenOnboarding, wasShownThisSession } = await import('../src/services/onboarding.js');

const memory = () => {
  const data = new Map();
  return { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => data.set(k, String(v)) };
};
const checklist = (created, dismissed = false) => ({
  steps: [{ id: 'create_project', done: created }, { id: 'add_data', done: false }, { id: 'run_pipeline', done: false }],
  done: created ? 1 : 0,
  total: 3,
  dismissed,
});

test('the welcome page opens while the user has no project of their own, once a session, until skipped', () => {
  assert.equal(shouldOpenOnboarding(checklist(false), { shownThisSession: false }), true);
  assert.equal(shouldOpenOnboarding(checklist(true), { shownThisSession: false }), false);
  assert.equal(shouldOpenOnboarding(checklist(false, true), { shownThisSession: false }), false);
  assert.equal(shouldOpenOnboarding(checklist(false), { shownThisSession: true }), false);
  assert.equal(shouldOpenOnboarding(null, { shownThisSession: false }), false);
});

test('the session flag', () => {
  const session = memory();
  assert.equal(wasShownThisSession(session), false);
  markShownThisSession(session);
  assert.equal(wasShownThisSession(session), true);
});
