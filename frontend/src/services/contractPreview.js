// Contract preview (docs/design/d21): a planned endpoint answers 501 until the backend implements it. Its response
// model and example are in the API's own /openapi.json, so a screen can be built and shown before its backend exists:
// the example comes from the backend, never from the frontend. Data built this way is marked (isPreview), and the
// screen shows <PreviewBadge>. Once the real route exists, the same call returns real data and the badge goes away.

const PREVIEW = Symbol('contractPreview');
const PLANNED_DETAIL = /^Planned for the /;

let specPromise = null;

/** True when a 501 response is a planned endpoint's (and not some other "not implemented"). */
export const isPlannedResponse = (error) =>
  error?.response?.status === 501 && PLANNED_DETAIL.test(String(error.response.data?.detail || ''));

/** True for data built from the contract's example instead of a real response. */
export const isPreview = (data) => Boolean(data && typeof data === 'object' && data[PREVIEW]);

const markPreview = (data) => {
  if (data && typeof data === 'object') Object.defineProperty(data, PREVIEW, { value: true });
  return data;
};

/** The OpenAPI document, fetched once (with the API client, so auth and project headers apply). */
const loadSpec = (client) => {
  if (!specPromise) {
    const base = String(client.defaults.baseURL || '');
    const origin = base.replace(/\/api\/v\d+\/?$/, '');
    specPromise = client.get(`${origin}/openapi.json`, { baseURL: '' }).then((r) => r.data).catch((err) => {
      specPromise = null; // allow a retry
      throw err;
    });
  }
  return specPromise;
};

const pathRegex = (template) =>
  new RegExp(`^${template.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replace(/{[^/}]+}/g, '[^/]+')}$`);

/** The path template and operation of the spec that serve this method and URL path (a literal segment beats a
 * parameter). */
const findOperation = (spec, method, path) => {
  const candidates = Object.entries(spec.paths || {})
    .filter(([template, ops]) => ops[method] && pathRegex(template).test(path))
    .sort(([a], [b]) => (a.match(/{/g) || []).length - (b.match(/{/g) || []).length);
  return candidates.length ? { template: candidates[0][0], operation: candidates[0][1][method] } : null;
};

/** The value a URL path gives a parameter of its template ("/datasets/{id}", "/datasets/ds_1" → "ds_1"). */
const paramValue = (template, path, name) => {
  const parts = template.split('/');
  const index = parts.indexOf(`{${name}}`);
  return index < 0 ? undefined : decodeURIComponent(path.split('/')[index] ?? '');
};

const resolveRef = (spec, ref) => spec.components?.schemas?.[ref.replace('#/components/schemas/', '')];

/** A value for a schema: the model's own example when it has one, otherwise built from its parts. */
const fromSchema = (spec, schema, depth = 0) => {
  if (!schema || depth > 8) return null;
  if (schema.$ref) return fromSchema(spec, resolveRef(spec, schema.$ref), depth + 1);
  if (Array.isArray(schema.examples) && schema.examples.length) return structuredClone(schema.examples[0]);
  const variants = schema.anyOf || schema.oneOf || schema.allOf;
  if (variants) {
    const real = variants.find((v) => v.type !== 'null') || variants[0];
    return fromSchema(spec, real, depth + 1);
  }
  if (schema.type === 'array') {
    const item = fromSchema(spec, schema.items, depth + 1);
    return item === null ? [] : [item];
  }
  if (schema.type === 'object' || schema.properties) {
    const out = {};
    Object.entries(schema.properties || {}).forEach(([key, prop]) => {
      out[key] = fromSchema(spec, prop, depth + 1);
    });
    return out;
  }
  return schema.default ?? null;
};

/** The example response of a planned endpoint, marked as preview data. */
export async function contractExample(client, method, url) {
  const spec = await loadSpec(client);
  const base = String(client.defaults.baseURL || '');
  const prefix = (base.match(/\/api\/v\d+/) || ['/api/v1'])[0];
  const path = `${prefix}${String(url).split('?')[0].replace(/^https?:\/\/[^/]+/, '').replace(prefix, '')}`;
  const found = findOperation(spec, String(method || 'get').toLowerCase(), path);
  if (!found) return markPreview({});
  const { template, operation } = found;
  const responses = operation.responses || {};
  const ok = ['200', '201', '202'].map((code) => responses[code]).find(Boolean);
  const json = ok?.content?.['application/json'];
  // The example for the requested resource (keyed by the path parameter that x-examples-param names) comes first,
  // then a whole-response example of the route (several list items), then one built from the models' examples.
  const param = operation['x-examples-param'];
  const keyed = param ? json?.examples?.[paramValue(template, path, param)] : undefined;
  const data = keyed !== undefined ? structuredClone(keyed.value)
    : json?.example !== undefined ? structuredClone(json.example) : json?.schema ? fromSchema(spec, json.schema) : null;
  return markPreview(data ?? {});
}
