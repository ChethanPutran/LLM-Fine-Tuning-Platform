// Contract preview (d21): a planned endpoint's 501 is answered with the example from the API's OpenAPI document.
import assert from 'node:assert/strict';
import { test } from 'node:test';

const { contractExample, isPlannedResponse, isPreview } = await import('../src/services/contractPreview.js');

const SPEC = {
  paths: {
    '/api/v1/sweeps': { get: { responses: { 200: { content: { 'application/json': { schema: { type: 'array', items: { $ref: '#/components/schemas/Sweep' } } } } } } } },
    '/api/v1/sweeps/{sweep_id}': { get: { responses: { 200: { content: { 'application/json': { schema: { $ref: '#/components/schemas/Sweep' } } } } } } },
    '/api/v1/sweeps/catalog': { get: { responses: { 200: { content: { 'application/json': { schema: { $ref: '#/components/schemas/Catalog' } } } } } } },
    '/api/v1/models': { get: { responses: { 200: { content: { 'application/json': { schema: { type: 'array', items: { $ref: '#/components/schemas/Sweep' } }, example: [{ name: 'a' }, { name: 'b' }] } } } } } },
    '/api/v1/datasets/{dataset_id}/statistics': { get: { 'x-examples-param': 'dataset_id', responses: { 200: { content: { 'application/json': {
      example: { rows: 10 }, examples: { ds_8f21: { summary: 'dataset_id = ds_8f21', value: { rows: 4206 } } },
    } } } } } },
    '/api/v1/audit/events': { get: { responses: { 200: { content: { 'application/json': { schema: { $ref: '#/components/schemas/Page_Event_' } } } } } } },
  },
  components: {
    schemas: {
      Sweep: { examples: [{ id: 'sw_1', name: 'lr sweep' }] },
      Catalog: { examples: [{ kinds: ['grid'] }] },
      Event: { examples: [{ id: 'ev_1' }] },
      Page_Event_: {
        properties: {
          items: { type: 'array', items: { $ref: '#/components/schemas/Event' } },
          next_cursor: { anyOf: [{ type: 'string' }, { type: 'null' }] },
        },
      },
    },
  },
};

let fetched = 0;
const client = {
  defaults: { baseURL: 'http://localhost:8000/api/v1' },
  get: async (url) => {
    fetched += 1;
    assert.equal(url, 'http://localhost:8000/openapi.json');
    return { data: SPEC };
  },
};

test('only a planned 501 is answered from the contract', () => {
  assert.equal(isPlannedResponse({ response: { status: 501, data: { detail: 'Planned for the Sweeps screen; ...' } } }), true);
  assert.equal(isPlannedResponse({ response: { status: 501, data: { detail: 'Docker is not available' } } }), false);
  assert.equal(isPlannedResponse({ response: { status: 404, data: { detail: 'Planned for the X screen' } } }), false);
});

test('a list, an item, a literal path and a page come from the examples, marked as preview', async () => {
  const list = await contractExample(client, 'get', '/sweeps?limit=5');
  assert.deepEqual(list, [{ id: 'sw_1', name: 'lr sweep' }]);
  assert.ok(isPreview(list));
  assert.deepEqual(await contractExample(client, 'GET', '/sweeps/sw_9'), { id: 'sw_1', name: 'lr sweep' });
  assert.deepEqual(await contractExample(client, 'get', '/sweeps/catalog'), { kinds: ['grid'] });
  assert.deepEqual(await contractExample(client, 'get', '/audit/events'), { items: [{ id: 'ev_1' }], next_cursor: null });
  assert.equal(fetched, 1, 'the OpenAPI document is fetched once');
  assert.equal(isPreview({ id: 'real' }), false);
});

test("a route's whole-response example wins over one built from the models", async () => {
  const list = await contractExample(client, 'get', '/models');
  assert.deepEqual(list, [{ name: 'a' }, { name: 'b' }]);
  assert.ok(isPreview(list));
});

test('an example keyed by the path parameter answers that resource; other values get the default', async () => {
  const keyed = await contractExample(client, 'get', '/datasets/ds_8f21/statistics');
  assert.deepEqual(keyed, { rows: 4206 });
  assert.ok(isPreview(keyed));
  assert.deepEqual(await contractExample(client, 'get', '/datasets/ds_other/statistics'), { rows: 10 });
});
