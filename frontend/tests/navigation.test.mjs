// The macOS-style sidebar: sections, item URLs and which row is active for a location.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { DASHBOARD_TABS, SECTIONS, activeItemId, itemHref, pageTitle, tabFromSearch, withTab } = await import(
  '../src/navigation/sections.js'
);

test('sections follow the redesign order and every item has a unique id', () => {
  assert.deepEqual(SECTIONS.map((s) => s.label), ['', 'Data', 'Build', 'Train', 'Ship', 'Admin']);
  assert.equal(SECTIONS[0].items[0].path, '/overview');
  const ids = SECTIONS.flatMap((s) => s.items.map((i) => i.id));
  assert.equal(new Set(ids).size, ids.length);
});

test('every dashboard tab has a sidebar row that opens it by URL', () => {
  const tabs = SECTIONS.flatMap((s) => s.items).filter((i) => i.tab).map((i) => i.tab);
  assert.deepEqual([...tabs].sort(), [...DASHBOARD_TABS].sort());
  const runs = SECTIONS.flatMap((s) => s.items).find((i) => i.id === 'runs');
  assert.equal(itemHref(runs), '/dashboard?tab=runs');
  assert.equal(tabFromSearch('?tab=runs'), 1);
  assert.equal(tabFromSearch('?tab=nope'), -1);
  assert.equal(tabFromSearch(''), -1);
  assert.equal(tabFromSearch(new URLSearchParams('tab=logs')), 4);
});

test('the active row comes from the path, the tab in the URL, or the stored tab', () => {
  assert.equal(activeItemId('/datasets', ''), 'datasets');
  assert.equal(activeItemId('/overview', ''), 'overview');
  assert.equal(activeItemId('/studio/models/g1', ''), 'studio');
  assert.equal(activeItemId('/dashboard', '?tab=artifacts'), 'artifacts');
  assert.equal(activeItemId('/dashboard', '', 2), 'history');
  assert.equal(activeItemId('/settings', ''), 'settings');
  assert.equal(activeItemId('/compute', ''), 'compute');
  assert.equal(activeItemId('/unknown', ''), null);
});

test('the toolbar title names the screen', () => {
  assert.equal(pageTitle('/dashboard', '?tab=runs'), 'Runs');
  assert.equal(pageTitle('/projects', ''), 'Projects');
  assert.equal(pageTitle('/elsewhere', ''), 'Modelwright');
});

test('setting the tab keeps the other query parameters', () => {
  assert.equal(withTab('?run=r1', 1).toString(), 'run=r1&tab=runs');
  assert.equal(withTab('?tab=logs', 5).get('tab'), 'artifacts');
  assert.equal(withTab('', 99).get('tab'), 'builder');
});

test('a run detail screen has its own title and keeps the Runs row active', () => {
  assert.equal(pageTitle('/runs/abc/checkpoints', ''), 'Checkpoints');
  assert.equal(pageTitle('/runs/abc/failure', '?step=train'), 'Failed run');
  assert.equal(activeItemId('/runs/abc/checkpoints', ''), 'runs');
  assert.equal(activeItemId('/recipes/rc_1', ''), 'recipes');
});
