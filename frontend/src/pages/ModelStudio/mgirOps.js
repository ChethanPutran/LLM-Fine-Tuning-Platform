// Pure edit operations on an MGIR package (docs/design/d09-graph-ir.md, d10 §2.2).
// The MGIR document is the source of truth; the canvas is derived from it. Every function returns a new package.

export const GRAPH_IN = '$in';
export const GRAPH_OUT = '$out';

const clone = (value) => structuredClone(value);

export const mainDefinitionName = (pkg) => {
  const sub = pkg?.submodels?.model || Object.values(pkg?.submodels || {})[0];
  return sub?.definition || Object.keys(pkg?.definitions || {})[0];
};

export const mainDefinition = (pkg) => pkg?.definitions?.[mainDefinitionName(pkg)];

const withDef = (pkg, edit) => {
  const next = clone(pkg);
  const name = mainDefinitionName(next);
  next.layout = next.layout || {};
  next.layout[name] = next.layout[name] || {};
  edit(next.definitions[name], next.layout[name], next);
  return next;
};

export const parseEndpoint = (text) => {
  const at = String(text).indexOf(':');
  return at < 0 ? null : { node: text.slice(0, at), port: text.slice(at + 1) };
};

const snake = (label) =>
  String(label)
    .replace(/([a-z0-9])([A-Z])/g, '$1_$2')
    .replace(/[^A-Za-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .toLowerCase() || 'node';

export const IDENTIFIER = /^[a-z_][a-z0-9_]{0,63}$/;

export const uniqueId = (definition, base) => {
  const taken = new Set([
    ...definition.nodes.map((n) => n.id),
    ...definition.inputs.map((p) => p.name),
    ...definition.outputs.map((p) => p.name),
  ]);
  let stem = snake(base);
  if (!/^[a-z_]/.test(stem)) stem = `n_${stem}`;
  if (!taken.has(stem)) return stem;
  for (let i = 1; ; i += 1) {
    if (!taken.has(`${stem}${i}`)) return `${stem}${i}`;
  }
};

/** Params a new node starts with: required fields get the backend's suggested value. */
export const initialParams = (manifest) => {
  const schema = manifest.params_schema || {};
  const params = {};
  (schema.required || []).forEach((name) => {
    const prop = schema.properties?.[name] || {};
    if (prop['x-suggested'] !== undefined) params[name] = prop['x-suggested'];
  });
  return params;
};

export const addNode = (pkg, manifest, position) => {
  let createdId = null;
  const next = withDef(pkg, (def, layout) => {
    createdId = uniqueId(def, manifest.label);
    def.nodes.push({ id: createdId, uid: createdId, op: manifest.id, params: initialParams(manifest) });
    layout[createdId] = [Math.round(position.x), Math.round(position.y)];
  });
  return { pkg: next, id: createdId };
};

export const removeElements = (pkg, nodeIds = [], edgeIds = []) =>
  withDef(pkg, (def, layout) => {
    const drop = new Set(nodeIds);
    const dropEdges = new Set(edgeIds);
    const inputs = new Set(def.inputs.map((p) => `${GRAPH_IN}:${p.name}`).filter((k) => drop.has(k)));
    const outputs = new Set(def.outputs.map((p) => `${GRAPH_OUT}:${p.name}`).filter((k) => drop.has(k)));
    def.nodes = def.nodes.filter((n) => !drop.has(n.id));
    def.inputs = def.inputs.filter((p) => !inputs.has(`${GRAPH_IN}:${p.name}`));
    def.outputs = def.outputs.filter((p) => !outputs.has(`${GRAPH_OUT}:${p.name}`));
    const gone = (ep) => {
      const e = parseEndpoint(ep);
      if (!e) return true;
      if (e.node === GRAPH_IN || e.node === GRAPH_OUT) return drop.has(`${e.node}:${e.port}`);
      return drop.has(e.node);
    };
    def.edges = def.edges.filter((e) => !dropEdges.has(edgeId(e)) && !gone(e.src) && !gone(e.dst));
    drop.forEach((id) => delete layout[id]);
  });

export const edgeId = (edge) => `${edge.src}->${edge.dst}`;

/** Connect src → dst; an input port takes one edge, so an existing edge into dst is replaced. */
export const connect = (pkg, src, dst) =>
  withDef(pkg, (def) => {
    def.edges = def.edges.filter((e) => e.dst !== dst);
    def.edges.push({ src, dst });
  });

export const setParam = (pkg, nodeId, name, value) =>
  withDef(pkg, (def) => {
    const node = def.nodes.find((n) => n.id === nodeId);
    if (!node) return;
    node.params = { ...(node.params || {}) };
    if (value === undefined) delete node.params[name];
    else node.params[name] = value;
  });

const renameEndpoint = (text, oldNode, newNode) => {
  const e = parseEndpoint(text);
  return e && e.node === oldNode ? `${newNode}:${e.port}` : text;
};

export const renameNode = (pkg, oldId, newId) =>
  withDef(pkg, (def, layout) => {
    const node = def.nodes.find((n) => n.id === oldId);
    if (!node) return;
    node.id = newId;
    def.edges = def.edges.map((e) => ({
      src: renameEndpoint(e.src, oldId, newId),
      dst: renameEndpoint(e.dst, oldId, newId),
    }));
    if (layout[oldId]) {
      layout[newId] = layout[oldId];
      delete layout[oldId];
    }
  });

export const renamePort = (pkg, kind, oldName, newName) =>
  withDef(pkg, (def, layout) => {
    const list = kind === GRAPH_IN ? def.inputs : def.outputs;
    const port = list.find((p) => p.name === oldName);
    if (!port) return;
    port.name = newName;
    const from = `${kind}:${oldName}`;
    const to = `${kind}:${newName}`;
    def.edges = def.edges.map((e) => ({
      src: e.src === from ? to : e.src,
      dst: e.dst === from ? to : e.dst,
    }));
    if (layout[from]) {
      layout[to] = layout[from];
      delete layout[from];
    }
  });

export const moveNode = (pkg, key, position) =>
  withDef(pkg, (_def, layout) => {
    layout[key] = [Math.round(position.x), Math.round(position.y)];
  });

export const setInputType = (pkg, name, type) =>
  withDef(pkg, (def) => {
    const port = def.inputs.find((p) => p.name === name);
    if (port) port.type = { ...(port.type || {}), ...type };
  });

export const addGraphPort = (pkg, kind, position) => {
  let created = null;
  const next = withDef(pkg, (def, layout) => {
    created = uniqueId(def, kind === GRAPH_IN ? 'x' : 'y');
    if (kind === GRAPH_IN) {
      def.inputs.push({ name: created, type: { dtype: 'float32', shape: ['B', 16] } });
    } else {
      def.outputs.push({ name: created });
    }
    layout[`${kind}:${created}`] = [Math.round(position.x), Math.round(position.y)];
  });
  return { pkg: next, id: `${kind}:${created}` };
};

export const setSymbolExample = (pkg, name, example) => {
  const next = clone(pkg);
  next.symbols = { ...(next.symbols || {}) };
  next.symbols[name] = { ...(next.symbols[name] || { kind: 'dim', min: 1 }), example };
  return next;
};

/** Apply a validator fix (`fixes[].op`, d09 §11.3). Returns the package unchanged for unknown ops. */
export const applyFix = (pkg, op, catalog) => {
  if (op.type === 'set_param') return setParam(pkg, op.node, op.param, op.value);
  if (op.type === 'set_input_dtype') {
    const def = mainDefinition(pkg);
    const source = def.edges.find((e) => e.dst === `${op.node}:x`);
    const from = source && parseEndpoint(source.src);
    if (from?.node === GRAPH_IN) return setInputType(pkg, from.port, { dtype: op.value });
    return pkg;
  }
  if (op.type === 'insert_before') {
    const manifest = catalog?.byId?.[op.op];
    if (!manifest) return pkg;
    const def = mainDefinition(pkg);
    const dst = `${op.node}:${op.port}`;
    const incoming = def.edges.find((e) => e.dst === dst);
    const layout = pkg.layout?.[mainDefinitionName(pkg)]?.[op.node] || [0, 0];
    const { pkg: withNode, id } = addNode(pkg, manifest, { x: layout[0] + 220, y: layout[1] - 60 });
    let next = withNode;
    Object.entries(op.params || {}).forEach(([k, v]) => {
      next = setParam(next, id, k, v);
    });
    const inPort = manifest.inputs[0]?.name || 'x';
    const outPort = manifest.outputs[0]?.name || 'out';
    if (incoming) next = connect(next, incoming.src, `${id}:${inPort}`);
    return connect(next, `${id}:${outPort}`, dst);
  }
  return pkg;
};

/** Simple layered layout: depth = longest path from a graph input (until ELK lands, d10 §2.3). */
export const tidyLayout = (pkg) =>
  withDef(pkg, (def, layout) => {
    const keys = [
      ...def.inputs.map((p) => `${GRAPH_IN}:${p.name}`),
      ...def.nodes.map((n) => n.id),
      ...def.outputs.map((p) => `${GRAPH_OUT}:${p.name}`),
    ];
    const keyOf = (ep) => {
      const e = parseEndpoint(ep);
      if (!e) return null;
      return e.node === GRAPH_IN || e.node === GRAPH_OUT ? `${e.node}:${e.port}` : e.node;
    };
    const parents = new Map(keys.map((k) => [k, []]));
    def.edges.forEach((e) => {
      const s = keyOf(e.src);
      const d = keyOf(e.dst);
      if (parents.has(d) && parents.has(s)) parents.get(d).push(s);
    });
    const depth = new Map();
    const visiting = new Set();
    const depthOf = (k) => {
      if (depth.has(k)) return depth.get(k);
      if (visiting.has(k)) return 0;
      visiting.add(k);
      const ps = parents.get(k) || [];
      const d = ps.length ? Math.max(...ps.map(depthOf)) + 1 : 0;
      visiting.delete(k);
      depth.set(k, d);
      return d;
    };
    keys.forEach(depthOf);
    const rows = new Map();
    keys.forEach((k) => {
      const d = depth.get(k);
      rows.set(d, [...(rows.get(d) || []), k]);
    });
    rows.forEach((row, d) => {
      row.forEach((k, i) => {
        layout[k] = [Math.round((i - (row.length - 1) / 2) * 260), d * 120];
      });
    });
  });

export const sanitizeName = (name) => snake(name).slice(0, 64);
