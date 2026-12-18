// The command palette's query prefixes and page matching.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { matchPages, parseQuery } = await import('../src/components/commandPalette/paletteQuery.js');

test('a prefix picks the search scope', () => {
  assert.deepEqual(parseQuery('train'), { q: 'train', scope: 'all' });
  assert.deepEqual(parseQuery('>run'), { q: 'run', scope: 'actions' });
  assert.deepEqual(parseQuery('# 12'), { q: '12', scope: 'runs' });
  assert.deepEqual(parseQuery('@asha'), { q: 'asha', scope: 'people' });
  assert.deepEqual(parseQuery(''), { q: '', scope: 'all' });
});

test('pages match on their label, case-insensitively', () => {
  const items = [{ label: 'Datasets' }, { label: 'Data pipelines' }, { label: 'Runs' }];
  assert.equal(matchPages(items, '').length, 3);
  assert.deepEqual(matchPages(items, 'DATA').map((i) => i.label), ['Datasets', 'Data pipelines']);
});
