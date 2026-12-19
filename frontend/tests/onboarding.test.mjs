// When the projects home opens the first-run page, and how skipping it is remembered per user.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { dismissOnboarding, isOnboardingDismissed, markShownThisSession, onboardingUser, shouldOpenOnboarding, wasShownThisSession } =
  await import('../src/services/onboarding.js');

const memory = () => {
  const data = new Map();
  return { getItem: (k) => (data.has(k) ? data.get(k) : null), setItem: (k, v) => data.set(k, String(v)) };
};
const checklist = (created) => ({
  steps: [{ id: 'create_project', done: created }, { id: 'add_data', done: false }, { id: 'run_pipeline', done: false }],
  done: created ? 1 : 0,
  total: 3,
});

test('the welcome page opens while the user has no project of their own, once a session, until skipped', () => {
  assert.equal(shouldOpenOnboarding(checklist(false), { dismissed: false, shownThisSession: false }), true);
  assert.equal(shouldOpenOnboarding(checklist(true), { dismissed: false, shownThisSession: false }), false);
  assert.equal(shouldOpenOnboarding(checklist(false), { dismissed: true, shownThisSession: false }), false);
  assert.equal(shouldOpenOnboarding(checklist(false), { dismissed: false, shownThisSession: true }), false);
  assert.equal(shouldOpenOnboarding(null, { dismissed: false, shownThisSession: false }), false);
});

test('skipping is remembered for that user only', () => {
  const storage = memory();
  assert.equal(isOnboardingDismissed('u1', storage), false);
  dismissOnboarding('u1', storage);
  dismissOnboarding('u1', storage);
  assert.equal(isOnboardingDismissed('u1', storage), true);
  assert.equal(isOnboardingDismissed('u2', storage), false);
  assert.equal(storage.getItem('modelwright.onboarding.dismissed'), '["u1"]');
});

test('a broken stored value counts as nobody skipped', () => {
  const storage = memory();
  storage.setItem('modelwright.onboarding.dismissed', '{oops');
  assert.equal(isOnboardingDismissed('u1', storage), false);
});

test('the session flag and the user key', () => {
  const session = memory();
  assert.equal(wasShownThisSession(session), false);
  markShownThisSession(session);
  assert.equal(wasShownThisSession(session), true);
  assert.equal(onboardingUser({ user_id: 'usr_1', subject: 's' }), 'usr_1');
  assert.equal(onboardingUser({ user_id: null, subject: 'anonymous' }), 'anonymous');
  assert.equal(onboardingUser(null), 'local');
});
