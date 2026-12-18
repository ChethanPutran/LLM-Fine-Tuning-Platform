// Lineage of one artifact (d16 §3): the inputs and steps that made it, and what
// later steps made from it, across the current project's stored runs.

import React, { useEffect, useState } from 'react';
import {
  Alert, Box, Button, Chip, CircularProgress, Dialog, DialogActions, DialogContent, DialogTitle,
  Link, Stack, Typography,
} from '@mui/material';
import { apiService } from '../../../services/api';

const RELATION_LABEL = {
  trained_on: 'trained on',
  derived_from: 'derived from',
  deployed_from: 'deployed from',
  evaluated_on: 'evaluated on',
  predicted_with: 'predicted with',
};

const errText = (err) =>
  (typeof err?.detail === 'string' && err.detail) || err?.message || 'Request failed';

// Edges reachable from `uri` in one direction, nearest first.
const walk = (edges, uri, upstream) => {
  const out = [];
  const seen = new Set([uri]);
  let frontier = [uri];
  let depth = 0;
  while (frontier.length) {
    depth += 1;
    const next = [];
    for (const edge of edges) {
      const near = upstream ? edge.dst : edge.src;
      const far = upstream ? edge.src : edge.dst;
      if (frontier.includes(near)) {
        out.push({ ...edge, depth, far });
        if (!seen.has(far)) {
          seen.add(far);
          next.push(far);
        }
      }
    }
    frontier = next;
  }
  return out;
};

const EdgeList = ({ title, rows, kinds, onNavigate, empty }) => (
  <Box sx={{ mb: 2 }}>
    <Typography variant="subtitle2" gutterBottom>{title}</Typography>
    {rows.length === 0 && <Typography variant="body2" color="text.secondary">{empty}</Typography>}
    <Stack spacing={0.75}>
      {rows.map((edge) => (
        <Box key={`${edge.execution_id}-${edge.node_id}-${edge.src}-${edge.dst}`} sx={{ pl: (edge.depth - 1) * 2 }}>
          <Stack direction="row" spacing={1} alignItems="center" sx={{ minWidth: 0 }}>
            <Chip size="small" variant="outlined" label={kinds[edge.far] || 'artifact'} />
            <Link component="button" variant="body2" underline="hover" title={edge.far} noWrap
                  sx={{ minWidth: 0, textAlign: 'left' }} onClick={() => onNavigate(edge.far)}>
              {edge.far}
            </Link>
          </Stack>
          <Typography variant="caption" color="text.secondary" display="block">
            {edge.dst} {RELATION_LABEL[edge.relation] || edge.relation} {edge.src}
            {' · '}{edge.step_name} in {edge.pipeline_name}
          </Typography>
        </Box>
      ))}
    </Stack>
  </Box>
);

export const LineageDialog = ({ uri, onClose, onNavigate }) => {
  const [state, setState] = useState({ uri: null, data: null, error: null });

  useEffect(() => {
    if (!uri) return undefined;
    let cancelled = false;
    apiService.getLineage(uri)
      .then((data) => { if (!cancelled) setState({ uri, data, error: null }); })
      .catch((err) => { if (!cancelled) setState({ uri, data: null, error: errText(err) }); });
    return () => { cancelled = true; };
  }, [uri]);

  const current = state.uri === uri ? state : { data: null, error: null };
  const edges = current.data?.edges || [];
  const kinds = Object.fromEntries((current.data?.nodes || []).map((n) => [n.uri, n.kind]));

  return (
    <Dialog open={Boolean(uri)} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>Lineage</DialogTitle>
      <DialogContent dividers>
        <Typography variant="body2" sx={{ mb: 2, wordBreak: 'break-all' }}>{uri}</Typography>
        {current.error && <Alert severity="error">{current.error}</Alert>}
        {!current.data && !current.error && <CircularProgress size={24} />}
        {current.data && (
          <>
            <EdgeList title="Made from" rows={walk(edges, uri, true)} kinds={kinds} onNavigate={onNavigate}
                      empty="No recorded inputs: a literal path, an upload, or a run from before lineage was recorded." />
            <EdgeList title="Used by" rows={walk(edges, uri, false)} kinds={kinds} onNavigate={onNavigate}
                      empty="No later step has used it yet." />
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
};
