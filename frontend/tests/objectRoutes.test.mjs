// Where backend object references and page keys open in the app.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { objectPath, pagePath } = await import('../src/navigation/objectRoutes.js');

test('object references open their screen, unknown kinds open nothing', () => {
  assert.equal(objectPath({ kind: 'run', id: 'e1' }), '/dashboard?tab=runs');
  assert.equal(objectPath({ kind: 'model_graph', id: 'mg 1' }), '/studio/models/mg%201');
  assert.equal(objectPath({ kind: 'comment', id: 'c1' }), null);
  assert.equal(objectPath(null), null);
});

test('backend page keys map to routes', () => {
  assert.equal(pagePath('templates'), '/templates');
  assert.equal(pagePath('new_project'), '/projects?new=1');
  assert.equal(pagePath('nope'), null);
});
