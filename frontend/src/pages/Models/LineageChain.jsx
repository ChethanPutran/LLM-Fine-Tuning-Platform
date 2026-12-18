// What a model version was made from and where it is used, as one chain of chips: inputs, steps, the model,
// then later uses (GET /pipelines/lineage, d16 §3).
import { useCallback } from 'react';
import { Box, Typography } from '@mui/material';
import { useApiData } from '../../hooks/useApiData';
import { getLineage } from './api';

const baseName = (uri) => String(uri || '').replace(/\/+$/, '').split('/').pop() || uri;

// Edges reachable from `uri` in one direction, nearest first.
const walk = (edges, uri, upstream) => {
  const out = [];
  const seen = new Set([uri]);
  let frontier = [uri];
  while (frontier.length) {
    const next = [];
    edges.forEach((edge) => {
      const near = upstream ? edge.dst : edge.src;
      const far = upstream ? edge.src : edge.dst;
      if (frontier.includes(near) && !seen.has(far)) {
        seen.add(far);
        out.push({ ...edge, far });
        next.push(far);
      }
    });
    frontier = next;
  }
  return out;
};

const Arrow = () => <Typography component="span" color="text.secondary" sx={{ fontSize: 12 }}>→</Typography>;

// One chip of the chain: an outlined box; this version itself in the accent colour.
const ChainChip = ({ text, title, current }) => (
  <Box component="span" title={title} sx={{
    px: 1.25, py: '6px', border: 1, borderRadius: '6px', fontSize: 11, whiteSpace: 'nowrap', bgcolor: 'background.paper',
    borderColor: current ? 'primary.main' : 'divider', color: current ? 'primary.main' : 'text.primary',
  }}>{text}</Box>
);

const Chain = ({ chips }) => (
  <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 0.75 }}>
    {chips.map((c, i) => (
      <Box key={c.key} sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.75 }}>
        {i > 0 && <Arrow />}
        <ChainChip text={c.text} title={c.title} current={c.self} />
      </Box>
    ))}
  </Box>
);

/** `steps`: the version's lineage from the API ([{label, kind, uri, current}]); otherwise it is read from the graph. */
export default function LineageChain({ uri, label, steps }) {
  if (steps?.length) {
    return <Chain chips={steps.map((s, i) => ({ key: `${i}-${s.label}`, text: s.label, title: s.uri || s.label, self: s.current }))} />;
  }
  return <GraphLineage uri={uri} label={label} />;
}

function GraphLineage({ uri, label }) {
  const loader = useCallback(() => (uri ? getLineage(uri, 'both') : Promise.resolve(null)), [uri]);
  const { data, error, loading } = useApiData(loader);
  if (!uri) return <Typography variant="body2" color="text.secondary">No stored artifact for this version.</Typography>;
  if (loading) return <Typography variant="body2" color="text.secondary">Loading lineage…</Typography>;
  if (error) return <Typography variant="body2" color="error.main">{error}</Typography>;
  const edges = data?.edges || [];
  const up = walk(edges, uri, true).reverse();
  const down = walk(edges, uri, false);
  const chips = [];
  up.forEach((e) => {
    chips.push({ key: `n-${e.far}`, text: baseName(e.far), title: e.far });
    chips.push({ key: `s-${e.execution_id}-${e.node_id}`, text: e.step_name, title: e.pipeline_name, step: true });
  });
  chips.push({ key: 'self', text: label, title: uri, self: true });
  down.forEach((e) => {
    chips.push({ key: `s-${e.execution_id}-${e.node_id}`, text: e.step_name, title: e.pipeline_name, step: true });
    chips.push({ key: `n-${e.far}`, text: baseName(e.far), title: e.far });
  });
  return (
    <>
      <Chain chips={chips} />
      {chips.length === 1 && <Typography variant="caption" sx={{ display: 'block', mt: 1 }}>No recorded inputs or uses yet.</Typography>}
    </>
  );
}
