// The pipeline canvas model: placement, edge sides and the status texts of the Workspace design.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const m = await import('../src/pages/Dashboard/components/builder/canvasModel.js');

test('nodes without a position are placed by level; saved positions are kept', () => {
  const placed = m.placeNodes(
    [{ id: 'a' }, { id: 'b' }, { id: 'c', position: { x: 5, y: 6 } }],
    [{ source: 'a', target: 'b' }],
  );
  assert.deepEqual(placed.map((n) => n.position), [{ x: 16, y: 40 }, { x: 186, y: 40 }, { x: 5, y: 6 }]);
});

test('edges run across a row, down a column, or down then across', () => {
  assert.deepEqual(m.edgeSides({ x: 16, y: 40 }, { x: 186, y: 40 }), { from: 'right', to: 'left' });
  assert.deepEqual(m.edgeSides({ x: 186, y: 40 }, { x: 186, y: 190 }), { from: 'bottom', to: 'top' });
  assert.deepEqual(m.edgeSides({ x: 186, y: 190 }, { x: 356, y: 340 }), { from: 'bottom', to: 'left' });
});

test('status texts follow the design', () => {
  assert.equal(m.runningDetail({ status: 'running', progress: 0.64, epoch: 19, epochs: 30 }), 'Epoch 19 / 30 · 64%');
  assert.deepEqual(m.statusLine({ status: 'completed', label: 'Pinned' }), { mark: '●', text: 'Pinned', tone: 'success' });
  assert.deepEqual(m.statusLine({ status: 'queued' }), { mark: '○', text: 'Waiting', tone: 'secondary' });
  assert.equal(m.inspectorStatus({ status: 'running', epoch: 19, epochs: 30 }).text, 'Running · epoch 19 of 30');
  assert.equal(m.elapsed('2026-12-18T06:05:48Z', Date.parse('2026-12-18T06:12:00Z')), '06:12');
  assert.equal(m.resourcesText({ cpus: 8, ram_gb: 12, gpus: 0 }), 'CPU 8 · RAM 12 GB · GPU none');
  assert.equal(m.settingText(0.0003), '3e-4');
  assert.equal(m.settingText(30), '30');
});

test('an edge is active from the running step to the next one', () => {
  assert.equal(m.edgeActive({ status: 'running' }, { status: 'queued' }), true);
  assert.equal(m.edgeActive({ status: 'running' }, { status: 'waiting' }), false);
});

test('draft steps snake four to a row and show their problems', () => {
  const steps = Array.from({ length: 8 }, (_, i) => ({ id: `s${i}`, name: `S${i}` }));
  const { nodes, edges } = m.draftCanvas({ status: 'pending', steps, problems: [{ step_id: 's4' }] });
  assert.deepEqual(nodes.map((n) => [n.position.x, n.position.y]),
    [[20, 60], [215, 60], [410, 60], [605, 60], [605, 230], [410, 230], [215, 230], [20, 230]]);
  assert.equal(nodes[4].tag, 'Draft · 1 problem');
  assert.equal(nodes[0].tag, 'Draft · not applied');
  assert.equal(edges.length, 7);
  assert.equal(m.draftCanvas({ status: 'applied', steps }).nodes.length, 0);
});

test('a builder pipeline is saved as a document with placed nodes and its input edges', () => {
  const doc = m.documentFromStages(
    [{ id: 'prep', type: 'preprocessing', name: 'Prep', config: { a: 1 } }, { id: 'train', type: 'training', name: 'Train', config: {} }],
    [{ source: 'prep', target: 'train', data: { fields: [{ fieldKey: 'dataset_path' }] } }],
  );
  assert.deepEqual(doc.edges, [{ source: 'prep', target: 'train', input: 'dataset_path' }]);
  assert.deepEqual(doc.nodes.map((n) => [n.id, n.settings, n.position]), [
    ['prep', { a: 1 }, { x: 16, y: 40 }],
    ['train', {}, { x: 186, y: 40 }],
  ]);
});
