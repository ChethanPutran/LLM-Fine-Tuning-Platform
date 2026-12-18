// The lineage graph (GET /pipelines/lineage) as one chain, newest on the left: what was made from the artifact, the
// artifact, then the runs and inputs it was made from. Runs become their own links between artifacts.

const baseName = (uri) => String(uri).split(/[\\/]/).filter(Boolean).pop() || uri;

export function lineageChain(graph, uri) {
  const nodes = Object.fromEntries((graph?.nodes || []).map((n) => [n.uri, n]));
  const edges = graph?.edges || [];
  const depth = { [uri]: 0 };
  const queue = [uri];
  while (queue.length) {
    const cur = queue.shift();
    edges.forEach((e) => {
      if (e.dst === cur && depth[e.src] === undefined) { depth[e.src] = depth[cur] - 2; queue.push(e.src); }
      if (e.src === cur && depth[e.dst] === undefined) { depth[e.dst] = depth[cur] + 2; queue.push(e.dst); }
    });
  }
  const items = Object.entries(depth).map(([u, d]) => {
    const n = nodes[u] || { uri: u, kind: 'artifact' };
    return { key: u, depth: d, kind: n.kind, label: n.label || baseName(u), sub: n.subtitle || n.ref || u, uri: u, selected: u === uri };
  });
  // The run that made each artifact, between the artifact and its inputs.
  const runs = {};
  edges.forEach((e) => {
    if (depth[e.dst] === undefined || !e.execution_id || runs[e.execution_id]) return;
    runs[e.execution_id] = {
      key: `run:${e.execution_id}`, depth: depth[e.dst] - 1, kind: 'run', execution_id: e.execution_id,
      label: e.run_number != null ? `run #${e.run_number}` : e.pipeline_name || 'run',
      sub: [e.step_name, e.started_at ? new Date(e.started_at).toLocaleDateString() : null].filter(Boolean).join(' · '),
    };
  });
  return [...items, ...Object.values(runs)].sort((a, b) => b.depth - a.depth);
}

/** The run that produced `uri`, from the lineage edges into it. */
export const producingRun = (graph, uri) => (graph?.edges || []).find((e) => e.dst === uri && e.execution_id)?.execution_id || null;
