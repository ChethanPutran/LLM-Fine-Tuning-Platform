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

const { formatDuration, timelineBars } = await import('../src/utils/format.js');

test('formatDuration picks seconds, minutes or hours', () => {
  assert.equal(formatDuration(45), '45s');
  assert.equal(formatDuration(185), '3m 05s');
  assert.equal(formatDuration(3720), '1h 02m');
  assert.equal(formatDuration(null), '');
});

test('timelineBars places steps on the run span', () => {
  const t0 = '2026-12-18T10:00:00Z';
  const bars = timelineBars([
    { node_id: 'a', started_at: t0, ended_at: '2026-12-18T10:01:00Z' },
    { node_id: 'b', started_at: '2026-12-18T10:01:00Z', ended_at: null },
    { node_id: 'c' },
  ], Date.parse('2026-12-18T10:04:00Z'));
  assert.deepEqual(bars.map((b) => [b.left, b.width, b.seconds]), [[0, 25, 60], [25, 75, 180], [null, null, null]]);
});

test('timelineBars without times has no bars', () => {
  assert.deepEqual(timelineBars([{ node_id: 'a' }]).map((b) => b.left), [null]);
  assert.deepEqual(timelineBars(undefined), []);
});

const { formatBytes } = await import('../src/utils/format.js');

test('formatBytes scales units', () => {
  assert.equal(formatBytes(512), '512 B');
  assert.equal(formatBytes(3.4 * 1024), '3.4 KB');
  assert.equal(formatBytes(120 * 1024 ** 2), '120 MB');
  assert.equal(formatBytes(null), '—');
});

test('formatBytes keeps a minimum unit', () => {
  assert.equal(formatBytes(410 * 1024, 'MB'), '0.4 MB');
  assert.equal(formatBytes(3 * 1024 ** 3, 'MB'), '3.0 GB');
});

const { formatShortDate, formatLastSeen } = await import('../src/utils/format.js');

test('formatShortDate and formatLastSeen give the admin screens\' short forms', () => {
  assert.equal(formatShortDate('2026-10-12T10:00:00Z'), '12 Oct');
  assert.equal(formatShortDate(null), '');
  const now = new Date('2026-12-18T12:00:00').getTime();
  assert.equal(formatLastSeen(new Date(now - 20000).toISOString(), now), 'Now');
  assert.equal(formatLastSeen(new Date(now - 10 * 60000).toISOString(), now), '10 min ago');
  assert.equal(formatLastSeen(new Date(now - 2 * 3600000).toISOString(), now), '2 h ago');
  assert.equal(formatLastSeen(new Date(now - 26 * 3600000).toISOString(), now), 'Yesterday');
  assert.equal(formatLastSeen(new Date('2026-12-14T09:00:00').toISOString(), now), 'Mon');
  assert.equal(formatLastSeen(new Date('2026-11-20T09:00:00').toISOString(), now), '20 Nov');
});

const { formatEventTime } = await import('../src/utils/format.js');

test('formatEventTime names the day within a week and adds the 24-hour time', () => {
  const now = new Date('2026-12-18T16:00:00').getTime();
  assert.equal(formatEventTime(new Date('2026-12-18T11:42:00').toISOString(), now), 'Today 11:42');
  assert.equal(formatEventTime(new Date('2026-12-17T18:20:00').toISOString(), now), 'Yesterday 18:20');
  assert.equal(formatEventTime(new Date('2026-12-14T17:11:00').toISOString(), now), 'Mon 17:11');
  assert.equal(formatEventTime(new Date('2026-11-02T09:02:00').toISOString(), now), '2 Nov 09:02');
});

const { formatDue } = await import('../src/utils/format.js');

test('formatDue gives weekday, day, month and time', () => {
  assert.equal(formatDue(new Date('2027-01-09T23:59:00').toISOString()), 'Sat 9 Jan, 23:59');
  assert.equal(formatDue(null), '');
});

const { formatSentDay } = await import('../src/utils/format.js');

test('formatSentDay counts whole days', () => {
  const now = new Date('2026-12-18T16:00:00').getTime();
  assert.equal(formatSentDay(new Date('2026-12-18T09:00:00').toISOString(), now), 'today');
  assert.equal(formatSentDay(new Date('2026-12-16T09:00:00').toISOString(), now), '2 days ago');
});

test('formatSpan and formatFeedTime read like the designs', async () => {
  const { formatSpan, formatFeedTime } = await import('../src/utils/format.js');
  assert.equal(formatSpan(180), '3 m');
  assert.equal(formatSpan(4320), '1 h 12 m');
  assert.equal(formatSpan(3720), '1 h 02 m');
  assert.equal(formatSpan(null), '—');
  const now = new Date(2026, 11, 18, 12, 0).getTime();
  assert.equal(formatFeedTime(new Date(2026, 11, 18, 10, 0).toISOString(), now), '2 h ago');
  assert.equal(formatFeedTime(new Date(2026, 11, 17, 10, 0).toISOString(), now), 'Yesterday');
  assert.equal(formatFeedTime(new Date(2026, 11, 14, 10, 0).toISOString(), now), 'Mon');
});
