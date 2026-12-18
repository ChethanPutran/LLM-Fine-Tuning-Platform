// Import a library model into Model Studio (redesign screen "ImportModel"): pick a source, analyse the model without
// its weights, see how much of it stays editable and which weights bind, then import. Sources, analysis and import
// are the backend's (GET /model-studio/import-sources, POST /model-studio/imports/analyses, POST /model-studio/imports).
import { useEffect, useState } from 'react';
import {
  Alert, Box, Button, Divider, FormControlLabel, LinearProgress, Paper, Switch, TextField, Typography,
} from '@mui/material';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { PreviewBadge, StatTile, ToolbarActions } from '../../components/ui';
import Segmented from '../../components/ui/Segmented.jsx';
import { isPreview } from '../../services/contractPreview.js';
import { formatBytes } from '../../utils/format';
import { errorText, outcomeNotice, runAction } from '../../utils/plannedActions';
import { analyse, getGraph, listSources, startImport } from './api';

const millions = (n) => (typeof n === 'number' ? `${(n / 1e6).toFixed(1)} M` : '—');

function Analysis({ result }) {
  const total = result.visual_nodes + result.opaque_nodes || 1;
  return (
    <>
      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(3, minmax(0, 1fr))' }}>
        <StatTile label="Graph nodes" value={result.graph_nodes} hint={result.structure_note} />
        <StatTile label="Pretrained weights" value={`${result.weights_bindable} / ${result.weights_total}`} hint="tensors can be bound" />
        <StatTile
          label="Parameters"
          value={millions(result.parameters)}
          hint={result.training_bytes_estimate ? `~${formatBytes(result.training_bytes_estimate)} to fine-tune` : undefined}
        />
      </Box>
      <Paper variant="outlined" sx={{ p: 1.5, borderRadius: '10px', display: 'flex', flexDirection: 'column', gap: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }}>How it will look in Model Studio</Typography>
          <Legend color="primary.main" label={`Visual ${result.visual_nodes}`} />
          <Legend color="text.disabled" label={`Opaque ${result.opaque_nodes}`} />
        </Box>
        <Box sx={{ display: 'flex', height: 12, gap: '2px' }} title={`${result.visual_nodes} visual nodes, ${result.opaque_nodes} opaque external nodes`}>
          <Box sx={{ flex: `${result.visual_nodes / total} 1 0`, bgcolor: 'primary.main', borderRadius: '4px 0 0 4px' }} />
          <Box sx={{ flex: `${result.opaque_nodes / total} 1 0`, bgcolor: 'text.disabled', borderRadius: '0 4px 4px 0' }} />
        </Box>
        <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.45 }}>{result.opaque_note}</Typography>
      </Paper>
      {(!!result.unbound_weights.length || result.head_replacement) && (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
          {!!result.unbound_weights.length && (
            <Box sx={{ display: 'flex', justifyContent: 'space-between', gap: 2, fontSize: 12 }}>
              <Typography sx={{ fontSize: 12 }}>Weights not bound</Typography>
              <Typography sx={{ fontSize: 12, fontFamily: 'monospace' }}>{result.unbound_weights.join(', ')}</Typography>
            </Box>
          )}
          {result.head_replacement && <Typography variant="caption">{result.head_replacement}</Typography>}
        </Box>
      )}
    </>
  );
}

const Legend = ({ color, label }) => (
  <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5, fontSize: 11 }}>
    <Box component="span" sx={{ width: 7, height: 7, borderRadius: '50%', bgcolor: color }} />{label}
  </Box>
);

export default function ImportModel() {
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const targetGraphId = params.get('graph');
  const [sources, setSources] = useState(null);
  const [sourceId, setSourceId] = useState(null);
  const [modelId, setModelId] = useState('');
  const [trust, setTrust] = useState(false);
  const [graph, setGraph] = useState(null);
  const [result, setResult] = useState(null);
  const [flags, setFlags] = useState({});
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listSources()
      .then((list) => {
        if (cancelled) return;
        const items = Array.isArray(list) ? list : [];
        setSources(items);
        setFlags((f) => ({ ...f, sources: isPreview(list) }));
        setSourceId((cur) => cur ?? items.find((s) => s.enabled)?.id ?? items[0]?.id ?? null);
      })
      .catch((e) => { if (!cancelled) { setSources([]); setNotice({ severity: 'error', text: errorText(e) }); } });
    if (targetGraphId) getGraph(targetGraphId).then((g) => { if (!cancelled) setGraph(g); }).catch(() => {});
    return () => { cancelled = true; };
  }, [targetGraphId]);

  const source = sources?.find((s) => s.id === sourceId) || null;
  const close = () => navigate(targetGraphId ? `/studio/models/${encodeURIComponent(targetGraphId)}` : '/studio/models');

  const chooseSource = (id) => { setSourceId(id); setResult(null); setNotice(null); };

  const runAnalysis = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const data = await analyse({ source: sourceId, model_id: modelId.trim() || null, file_id: null, trust_remote_code: trust, target_graph_id: targetGraphId });
      setResult(data);
      setFlags((f) => ({ ...f, analysis: isPreview(data) }));
    } catch (e) {
      setNotice({ severity: 'error', text: errorText(e) });
    } finally {
      setBusy(false);
    }
  };

  const doImport = async () => {
    setBusy(true);
    const outcome = await runAction(() => startImport({ analysis_id: result.analysis_id, trust_remote_code: trust, target_graph_id: targetGraphId, name: null }));
    setBusy(false);
    if (outcome.data) setNotice({ severity: 'success', text: `Import started (job ${outcome.data.job_id}). The graph opens in Model Studio when it is done.` });
    else setNotice(outcomeNotice(outcome));
  };

  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', pt: 2 }}>
      <ToolbarActions>
        <PreviewBadge show={Object.values(flags).some(Boolean)} />
      </ToolbarActions>
      <Paper variant="outlined" role="dialog" aria-label="Import model" sx={{ width: 680, maxWidth: '100%', borderRadius: '14px', overflow: 'hidden', boxShadow: 6 }}>
        <Box sx={{ px: 2.5, pt: 2, pb: 1.5, display: 'flex', alignItems: 'center', gap: 1.5, borderBottom: 1, borderColor: 'divider', flexWrap: 'wrap' }}>
          <Box sx={{ flexGrow: 1 }}>
            <Typography sx={{ fontSize: 15, fontWeight: 700 }}>Import model</Typography>
            {graph && <Typography variant="caption">Into {graph.name} · revision {graph.revision_count ?? graph.revision}</Typography>}
          </Box>
          {sources && (
            <Segmented
              ariaLabel="Source"
              value={sourceId}
              onChange={chooseSource}
              options={sources.map((s) => ({ value: s.id, label: s.label, disabled: !s.enabled }))}
            />
          )}
        </Box>
        {!sources && <LinearProgress />}
        <Box sx={{ px: 2.5, py: 2, display: 'flex', flexDirection: 'column', gap: 1.75 }}>
          {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}
          {source && !source.enabled && source.disabled_reason && <Alert severity="info">{source.disabled_reason}</Alert>}
          {source?.input === 'model_id' && (
            <Box>
              <Typography variant="overline" color="text.secondary">Model id</Typography>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <TextField
                  size="small"
                  fullWidth
                  value={modelId}
                  placeholder={source.placeholder || ''}
                  onChange={(e) => setModelId(e.target.value)}
                  slotProps={{ htmlInput: { 'aria-label': 'Model id', style: { fontFamily: 'monospace', fontSize: 12 } } }}
                />
                <Button variant="outlined" onClick={runAnalysis} disabled={busy || !source.enabled || !modelId.trim()}>Analyse</Button>
              </Box>
              {result && <Typography variant="caption">{result.model_class} · {result.note}</Typography>}
            </Box>
          )}
          {source?.input === 'file' && (
            <Alert severity="info">Choosing a Python file is not available yet: the upload for this source is not in the API contract.</Alert>
          )}
          {result && <Analysis result={result} />}
          {source?.supports_remote_code && (
            <FormControlLabel
              control={<Switch size="small" checked={trust} onChange={(e) => setTrust(e.target.checked)} />}
              label={(
                <Typography sx={{ fontSize: 12 }}>
                  Allow remote code (<Box component="span" sx={{ fontFamily: 'monospace' }}>trust_remote_code</Box>)
                  {result?.requires_remote_code && !trust ? ' · this model needs it' : ''}
                </Typography>
              )}
            />
          )}
        </Box>
        <Divider />
        <Box sx={{ display: 'flex', gap: 1, px: 2.5, py: 1.5, bgcolor: 'action.hover', justifyContent: 'flex-end' }}>
          <Button variant="outlined" onClick={close}>Cancel</Button>
          <Button variant="contained" onClick={doImport} disabled={busy || !result || (result.requires_remote_code && !trust)}>Import</Button>
        </Box>
      </Paper>
    </Box>
  );
}
