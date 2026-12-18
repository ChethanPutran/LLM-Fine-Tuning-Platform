// Read-only graph data for GraphPreview from an MGIR package definition, the catalog and a validation report.
import { GRAPH_IN, GRAPH_OUT, parseEndpoint } from '../../mgirOps.js';

const keyOf = (ep) => {
  const e = parseEndpoint(ep);
  if (!e) return null;
  return e.node === GRAPH_IN || e.node === GRAPH_OUT ? `${e.node}:${e.port}` : e.node;
};

/** The text of a type as the validator reports it (a string in the contract, an object with a label today). */
export const typeText = (t) => (t == null ? '' : typeof t === 'string' ? t : t.label || t.text || '');

/** Colour of an inspected module's square by its category (tensor inspector). */
export const KIND_COLOUR = { input: 'secondary.main', module: 'primary.main', output: 'success.main' };

const formatValue = (value) => (Array.isArray(value) ? `(${value.join(', ')})` : String(value));

/** Short subtitle of a node: its inline parameters (as on the canvas). */
export const nodeSubtitle = (node, manifest) => {
  const inline = (manifest?.ui?.inline_params || []).filter((k) => node.params?.[k] !== undefined);
  return inline.length ? inline.map((k) => `${k} ${formatValue(node.params[k])}`).join(' · ') : node.id;
};

export const nodeTitle = (node, manifest) => manifest?.label || node.op;

/**
 * `{nodes, edges}` for GraphPreview. `decorate(key, node)` may return extra node fields (tone, tag, ...).
 * Positions come from the package layout when every node has one.
 */
export function definitionView(pkg, defName, { catalog, report, decorate } = {}) {
  const def = pkg?.definitions?.[defName];
  if (!def) return { nodes: [], edges: [] };
  const layout = pkg.layout?.[defName] || {};
  const at = (k) => (layout[k] ? { x: layout[k][0], y: layout[k][1] } : undefined);
  const extra = (k, n) => (decorate ? decorate(k, n) || {} : {});
  const nodes = [
    ...def.inputs.map((p) => {
      const k = `${GRAPH_IN}:${p.name}`;
      return { id: k, title: p.name, sub: typeText(report?.inputs?.[p.name]) || 'input', color: 'secondary.main', mono: true, position: at(k), ...extra(k) };
    }),
    ...def.nodes.map((n) => {
      const m = catalog?.byId?.[n.op];
      return { id: n.id, title: nodeTitle(n, m), sub: nodeSubtitle(n, m), color: m?.ui?.color, position: at(n.id), ...extra(n.id, n) };
    }),
    ...def.outputs.map((p) => {
      const k = `${GRAPH_OUT}:${p.name}`;
      return { id: k, title: p.name, sub: typeText(report?.outputs?.[p.name]) || 'output', color: 'success.main', mono: true, position: at(k), ...extra(k) };
    }),
  ];
  if (nodes.some((n) => !n.position)) nodes.forEach((n) => delete n.position);
  const types = Object.fromEntries((report?.edges || []).map((e) => [`${e.src}->${e.dst}`, typeText(e.type)]));
  const edges = def.edges
    .map((e) => ({ source: keyOf(e.src), target: keyOf(e.dst), label: types[`${e.src}->${e.dst}`] || undefined, src: e.src, dst: e.dst }))
    .filter((e) => e.source && e.target);
  return { nodes, edges };
}
