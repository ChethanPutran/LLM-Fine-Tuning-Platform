// Shared display formatting used by the runs list, the overview and the artifacts tab.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { formatTime, runProgress } = await import('../src/utils/format.js');

test('formatTime is empty for missing or invalid times', () => {
  assert.equal(formatTime(''), '');
  assert.equal(formatTime(null), '');
  assert.equal(formatTime('not a date'), '');
  assert.notEqual(formatTime('2026-12-18T10:00:00Z'), '');
});

test('runProgress counts completed steps of the run', () => {
  assert.deepEqual(runProgress({ completed_nodes: ['a', 'b'], nodes: 3 }), { done: 2, total: 3 });
  assert.deepEqual(runProgress({ steps: [{}, {}] }), { done: 0, total: 2 });
  assert.deepEqual(runProgress(undefined), { done: 0, total: 0 });
});
