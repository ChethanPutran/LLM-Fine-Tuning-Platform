// Tensor inspector (d21 "TensorInspector"): run one batch of a dataset through a graph revision and inspect every
// node's output and parameter statistics. Data: GET revisions and /datasets, POST and GET .../inspections.
import { useMemo, useRef, useState } from 'react';
import { Alert, Box, Button, CircularProgress, MenuItem, TextField } from '@mui/material';
import ViewFrame from '../../../../components/ui/ViewFrame';
import StatusDot from '../../../../components/ui/StatusDot';
import { isPreview } from '../../../../services/contractPreview';
import GraphPreview from './GraphPreview.jsx';
import TensorStatsPanel from './TensorStatsPanel.jsx';
import { definitionView } from './graphView.js';
import { PLANNED_NOTICE, errorText, shapeText, useLoad } from './viewUtils.js';
import { getDatasets, getInspection, getRevisions, startInspection } from '../../api.js';
import { mainDefinitionName, parseEndpoint } from '../../mgirOps.js';

const POLL_MS = 1000;
const LIVE = new Set(['queued', 'running']);
const field = { '& .MuiInputBase-root': { fontSize: 12 } };

export default function TensorInspector({ onClose, pkg, graphId, catalog, report, selection }) {
  const revisions = useLoad(() => getRevisions(graphId), graphId);
  const datasets = useLoad(getDatasets, 'datasets');
  const [form, setForm] = useState({ revision: '', dataset_id: '', split: '', batch_size: 8 });
  const [run, setRun] = useState({ inspection: null, error: null, running: false, planned: false });
  const [nodeId, setNodeId] = useState(selection);
  const timer = useRef(null);

  const list = Array.isArray(datasets.data) ? datasets.data : datasets.data?.datasets || [];
  const revs = Array.isArray(revisions.data) ? revisions.data : [];
  const inspection = run.inspection;
  const defName = mainDefinitionName(pkg);
  const view = useMemo(() => {
    const v = definitionView(pkg, defName, { catalog, report, decorate: (k) => (k === nodeId ? { tone: 'selected' } : null) });
    // After a batch, edges show the measured output shape of their source node.
    v.edges = v.edges.map((e) => {
      const out = inspection?.nodes?.[parseEndpoint(e.src)?.node]?.output;
      return out ? { ...e, label: shapeText(out.shape) } : e;
    });
    return v;
  }, [pkg, defName, catalog, report, nodeId, inspection]);

  const poll = (id) => {
    getInspection(graphId, id)
      .then((i) => {
        setRun((r) => ({ ...r, inspection: i, running: LIVE.has(i.status) }));
        setNodeId((cur) => (i.nodes?.[cur] ? cur : Object.keys(i.nodes || {})[0] ?? cur));
        if (LIVE.has(i.status) && !isPreview(i)) timer.current = setTimeout(() => poll(id), POLL_MS);
      })
      .catch((err) => setRun((r) => ({ ...r, running: false, error: errorText(err) })));
  };

  const start = () => {
    clearTimeout(timer.current);
    setRun({ inspection: null, error: null, running: true, planned: false });
    startInspection(graphId, {
      revision: form.revision || null, dataset_id: form.dataset_id, split: form.split || null,
      batch_size: Number(form.batch_size), checkpoint: null, seed: 42,
    })
      .then((r) => {
        const planned = isPreview(r);
        setRun((s) => ({ ...s, planned }));
        // A planned endpoint returns no job id; the inspection GET then answers with its contract example.
        poll(r?.job_id || 'example');
      })
      .catch((err) => setRun({ inspection: null, error: errorText(err), running: false, planned: false }));
  };

  const status = inspection?.status;
  return (
    <ViewFrame
      onClose={() => { clearTimeout(timer.current); onClose(); }}
      title={pkg.name}
      subtitle={inspection ? `one batch of ${inspection.batch_size} from ${inspection.dataset_id}${inspection.split ? ` / ${inspection.split}` : ''}` : 'Tensor inspector · run one batch through the graph'}
      preview={run.planned || isPreview(inspection)}
      actions={
        <>
          <TextField select size="small" label="Revision" value={form.revision} onChange={(e) => setForm({ ...form, revision: e.target.value })} sx={{ width: 150, ...field }} slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}>
            <MenuItem value="">Working copy</MenuItem>
            {revs.map((r, i) => <MenuItem key={r.hash} value={r.hash}>rev {r.number ?? revs.length - i}</MenuItem>)}
          </TextField>
          <TextField select size="small" label="Dataset" value={form.dataset_id} onChange={(e) => setForm({ ...form, dataset_id: e.target.value })} sx={{ width: 180, ...field }}>
            {list.map((d) => <MenuItem key={d.id} value={d.id}>{d.name || d.id}</MenuItem>)}
            {!list.length && <MenuItem disabled value="">No datasets</MenuItem>}
          </TextField>
          <TextField size="small" label="Split" placeholder="sub-folder" value={form.split} onChange={(e) => setForm({ ...form, split: e.target.value })} sx={{ width: 100, ...field }} />
          <TextField size="small" type="number" label="Batch" value={form.batch_size} onChange={(e) => setForm({ ...form, batch_size: e.target.value })} sx={{ width: 76, ...field }} />
          {status && <StatusDot status={status} label={status === 'completed' ? `Batch ran${inspection.duration_ms != null ? ` · ${inspection.duration_ms} ms` : ''}` : undefined} />}
          <Button size="small" variant="contained" onClick={start} disabled={run.running || !form.dataset_id} startIcon={run.running ? <CircularProgress size={14} color="inherit" /> : null}>
            Run One Batch
          </Button>
        </>
      }
    >
      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        {run.planned && <Alert severity="warning" sx={{ borderRadius: 0 }}>{PLANNED_NOTICE} The statistics shown are the contract example.</Alert>}
        {(run.error || inspection?.error) && <Alert severity="error" sx={{ borderRadius: 0 }}>{run.error || inspection.error}</Alert>}
        <Box sx={{ flex: 1, minHeight: 0 }}>
          <GraphPreview nodes={view.nodes} edges={view.edges} onNodeClick={setNodeId} />
        </Box>
      </Box>
      <Box sx={{ width: 320, flexShrink: 0, borderLeft: 1, borderColor: 'divider', overflowY: 'auto', bgcolor: 'background.default' }}>
        <TensorStatsPanel graphId={graphId} inspection={inspection} nodeId={nodeId} onNode={setNodeId} />
      </Box>
    </ViewFrame>
  );
}
