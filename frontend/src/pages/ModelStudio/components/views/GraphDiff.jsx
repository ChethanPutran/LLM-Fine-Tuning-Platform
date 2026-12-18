// Graph diff (d21 "GraphDiff"): compare two revisions of the graph, merged or side by side, with the changed settings,
// size deltas and the runs trained on each revision; restore the older one. Data: GET revisions (+ one revision),
// GET /model-graphs/{id}/diff and /runs, PUT /model-graphs/{id} to restore.
import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Link, MenuItem, Paper, Table, TableBody,
  TableCell, TableHead, TableRow, TextField, Typography,
} from '@mui/material';
import SegmentedControl from '../../../../components/ui/SegmentedControl';
import ViewFrame from '../../../../components/ui/ViewFrame';
import KeyValueList from '../../../../components/ui/KeyValueList';
import { formatBytes } from '../../../../utils/format';
import { isPreview } from '../../../../services/contractPreview';
import GraphPreview from './GraphPreview.jsx';
import { definitionView } from './graphView.js';
import { errorText, formatCount, useLoad } from './viewUtils.js';
import { getGraphDiff, getGraphRuns, getRevision, getRevisions, saveGraph } from '../../api.js';
import { mainDefinitionName } from '../../mgirOps.js';

const WORKING = 'working';
const STATUS = {
  added: { tone: 'success', tag: '+ Added', sign: '+' },
  removed: { tone: 'error', tag: '− Removed', sign: '−', dashed: true, strike: true, faded: true },
  changed: { tone: 'info', tag: '~ Changed', sign: '~' },
  unchanged: {},
};
const field = { '& .MuiInputBase-root': { fontSize: 12 } };

const delta = (a, b, fmt) => (a == null || b == null ? '—' : `${b - a >= 0 ? '+' : '−'}${fmt(Math.abs(b - a))}`);

function Side({ title, pkg, catalog, statusOf }) {
  const view = useMemo(() => {
    if (!pkg) return { nodes: [], edges: [] };
    return definitionView(pkg, mainDefinitionName(pkg), { catalog, decorate: (k, n) => { const s = STATUS[statusOf(n?.uid || k)]; return s?.tone ? { tone: s.tone, tag: s.tag, dashed: s.dashed } : null; } });
  }, [pkg, catalog, statusOf]);
  return (
    <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column', borderRight: 1, borderColor: 'divider' }}>
      <Typography sx={{ fontSize: 12, fontWeight: 600, px: 1.5, py: 0.75, borderBottom: 1, borderColor: 'divider' }}>{title}</Typography>
      <Box sx={{ flex: 1, minHeight: 0 }}><GraphPreview nodes={view.nodes} edges={view.edges} /></Box>
    </Box>
  );
}

export default function GraphDiff({ onClose, pkg, graphId, catalog, onLoad }) {
  const navigate = useNavigate();
  const revisions = useLoad(() => getRevisions(graphId), graphId);
  const revs = useMemo(() => (Array.isArray(revisions.data) ? revisions.data : []), [revisions.data]);
  const [picked, setPicked] = useState({ base: null, head: WORKING });
  const [layout, setLayout] = useState('merged');
  const [confirm, setConfirm] = useState(false);
  const [notice, setNotice] = useState(null);
  const base = picked.base || revs[1]?.hash || revs[0]?.hash || null;
  const head = picked.head;
  const numberOf = (hash) => {
    if (hash === WORKING) return 'working copy';
    const i = revs.findIndex((r) => r.hash === hash);
    return i < 0 ? String(hash).slice(0, 14) : `rev ${revs[i].number ?? revs.length - i}`;
  };

  const diff = useLoad(() => getGraphDiff(graphId, base, head), base ? `${base}|${head}` : null);
  const basePkg = useLoad(() => getRevision(graphId, base), base);
  const headPkg = useLoad(() => getRevision(graphId, head), head !== WORKING ? head : null);
  const runs = useLoad(() => Promise.all([getGraphRuns(graphId, base), head === WORKING ? [] : getGraphRuns(graphId, head)]), base ? `${base}|${head}` : null);

  const d = diff.data;
  const byUid = useMemo(() => Object.fromEntries((d?.nodes || []).map((n) => [n.uid, n.status])), [d]);
  const statusOf = useMemo(() => (uid) => byUid[uid], [byUid]);
  const merged = useMemo(() => ({
    nodes: (d?.nodes || []).map((n) => {
      const s = STATUS[n.status] || {};
      return { id: n.uid, title: n.label, sub: n.id, tone: s.tone, tag: s.tag, dashed: s.dashed, strike: s.strike, faded: s.faded };
    }),
    edges: (d?.edges || []).map((e) => ({
      source: e.src.split(':')[0], target: e.dst.split(':')[0],
      tone: e.status === 'added' ? 'success' : e.status === 'removed' ? 'error' : undefined, dashed: e.status === 'removed',
    })),
  }), [d]);
  const size = d?.size;
  const runRows = [...(runs.data?.[0] || []).map((r) => ({ ...r, side: numberOf(base) })), ...(runs.data?.[1] || []).map((r) => ({ ...r, side: numberOf(head) }))];

  const restore = () => {
    setConfirm(false);
    saveGraph(graphId, basePkg.data)
      .then((g) => onLoad(g.id || graphId, basePkg.data))
      .catch((err) => setNotice(errorText(err)));
  };

  const revOptions = revs.map((r, i) => <MenuItem key={r.hash} value={r.hash}>rev {r.number ?? revs.length - i}{r.author?.name ? ` · ${r.author.name}` : ''}</MenuItem>);
  return (
    <ViewFrame
      onClose={onClose}
      title={`${pkg.name} · compare revisions`}
      subtitle="Model Studio · graph diff"
      preview={diff.preview || (runs.data || []).some(isPreview)}
      actions={
        <>
          <TextField select size="small" label="Base" value={base || ''} onChange={(e) => setPicked({ ...picked, base: e.target.value })} sx={{ width: 150, ...field }}>{revOptions}</TextField>
          <Typography variant="caption" color="text.secondary">→</Typography>
          <TextField select size="small" label="Head" value={head} onChange={(e) => setPicked({ ...picked, head: e.target.value })} sx={{ width: 150, ...field }}>
            <MenuItem value={WORKING}>Working copy</MenuItem>
            {revOptions}
          </TextField>
          <SegmentedControl ariaLabel="Diff layout" value={layout} onChange={setLayout} options={[{ id: 'merged', label: 'Merged' }, { id: 'side', label: 'Side by side' }]} />
          <Button size="small" variant="outlined" disabled={!basePkg.data} onClick={() => setConfirm(true)}>Restore {numberOf(base)}…</Button>
          <Button size="small" variant="contained" disabled={runRows.length < 2} onClick={() => navigate('/dashboard?tab=runs')}>Compare Runs Trained on These</Button>
        </>
      }
    >
      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        {(diff.error || revisions.error || notice) && <Alert severity="error" sx={{ borderRadius: 0 }}>{diff.error || revisions.error || notice}</Alert>}
        {!revisions.loading && !revs.length && <Alert severity="info" sx={{ borderRadius: 0 }}>Save the graph to create a revision to compare against.</Alert>}
        <Box sx={{ flex: 1, minHeight: 0, display: 'flex', position: 'relative' }}>
          {layout === 'merged' ? (
            <Box sx={{ flex: 1 }}><GraphPreview nodes={merged.nodes} edges={merged.edges} /></Box>
          ) : (
            <>
              <Side title={numberOf(base)} pkg={basePkg.data} catalog={catalog} statusOf={statusOf} />
              <Side title={numberOf(head)} pkg={head === WORKING ? pkg : headPkg.data} catalog={catalog} statusOf={statusOf} />
            </>
          )}
          {d?.counts && (
            <Box sx={{ position: 'absolute', left: 12, bottom: 12, display: 'flex', gap: 0.75 }}>
              {['added', 'removed', 'changed', 'unchanged'].map((k) => (
                <Chip key={k} size="small" variant="outlined" color={STATUS[k].tone || 'default'} label={`${STATUS[k].sign || ''} ${k} ${d.counts[k] ?? 0}`} sx={{ bgcolor: 'background.paper', textTransform: 'capitalize' }} />
              ))}
            </Box>
          )}
        </Box>
        <Box sx={{ borderTop: 1, borderColor: 'divider', p: 2, display: 'grid', gridTemplateColumns: 'minmax(0, 2fr) minmax(0, 1fr)', gap: 2, maxHeight: '42%', overflow: 'auto' }}>
          <Paper variant="outlined" sx={{ borderRadius: '10px', overflow: 'auto' }}>
            <Typography sx={{ fontSize: 13, fontWeight: 600, px: 2, pt: 1.5, pb: 0.5 }}>Changed settings</Typography>
            <Table size="small">
              <TableHead>
                <TableRow><TableCell>Change</TableCell><TableCell>Node</TableCell><TableCell>Setting</TableCell><TableCell>{numberOf(base)}</TableCell><TableCell>{numberOf(head)}</TableCell></TableRow>
              </TableHead>
              <TableBody>
                {(d?.changes || []).map((c, i) => (
                  <TableRow key={i}>
                    <TableCell sx={{ color: `${STATUS[c.kind]?.tone}.main`, fontWeight: 600, whiteSpace: 'nowrap' }}>{STATUS[c.kind]?.tag}</TableCell>
                    <TableCell>{c.label}</TableCell>
                    <TableCell sx={{ fontFamily: 'monospace', fontSize: 12 }}>{c.setting || 'node'}</TableCell>
                    <TableCell sx={{ color: 'text.secondary' }}>{c.before ?? '—'}</TableCell>
                    <TableCell>{c.after ?? '—'}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Paper>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Paper variant="outlined" sx={{ borderRadius: '10px', p: 2, display: 'flex', flexDirection: 'column', gap: 1 }}>
              <Typography sx={{ fontSize: 13, fontWeight: 600 }}>Size</Typography>
              {size && (
                <KeyValueList
                  rows={[
                    ['Parameters', `${formatCount(size.parameters_before)} → ${formatCount(size.parameters_after)} (${delta(size.parameters_before, size.parameters_after, formatCount)})`],
                    [`Est. peak memory${size.batch_example ? `, batch ${size.batch_example}` : ''}`, `${formatBytes(size.training_bytes_before)} → ${formatBytes(size.training_bytes_after)} (${delta(size.training_bytes_before, size.training_bytes_after, formatBytes)})`],
                    ['Nodes', `${size.nodes_before} → ${size.nodes_after}`],
                  ]}
                />
              )}
            </Paper>
            <Paper variant="outlined" sx={{ borderRadius: '10px', p: 2, display: 'flex', flexDirection: 'column', gap: 1 }}>
              <Typography sx={{ fontSize: 13, fontWeight: 600 }}>Runs trained on each revision</Typography>
              {!runRows.length && <Typography variant="caption" color="text.secondary">No runs trained these revisions yet.</Typography>}
              {runRows.map((r) => (
                <Box key={`${r.side}-${r.execution_id}`} sx={{ display: 'flex', alignItems: 'center', gap: 1, fontSize: 12 }}>
                  <Typography sx={{ fontFamily: 'monospace', fontSize: 11, color: 'text.secondary', width: 90 }}>{r.side}</Typography>
                  <Link component="button" onClick={() => navigate('/dashboard?tab=runs')} sx={{ fontSize: 12 }}>{r.name}</Link>
                  <Box sx={{ flex: 1 }} />
                  <Typography sx={{ fontSize: 12 }}>
                    {Object.entries(r.metrics || {}).map(([k, v]) => <span key={k}>{k} <b>{typeof v === 'number' ? v.toFixed(3) : v}</b> </span>)}
                  </Typography>
                </Box>
              ))}
            </Paper>
          </Box>
        </Box>
      </Box>
      <Dialog open={confirm} onClose={() => setConfirm(false)}>
        <DialogTitle>Restore {numberOf(base)}?</DialogTitle>
        <DialogContent>
          <Typography variant="body2">The graph is saved with the package of {numberOf(base)} as a new revision. Unsaved changes of the working copy are replaced.</Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setConfirm(false)}>Cancel</Button>
          <Button variant="contained" onClick={restore}>Restore</Button>
        </DialogActions>
      </Dialog>
    </ViewFrame>
  );
}
