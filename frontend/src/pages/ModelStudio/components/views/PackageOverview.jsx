// Package overview (d21 "PackageOverview"): each submodel of the package with its inputs, outputs, blocks and size,
// the dataset it trains on and the read-only training side. Data: the package, POST /model-studio/validate per
// submodel definition, GET /datasets (+ details) and the training stage of GET /pipelines/stages.
import { useMemo, useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';
import { Alert, Box, Button, Link, MenuItem, Paper, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { ArrowForward, LockOutlined } from '@mui/icons-material';
import StatusDot from '../../../../components/ui/StatusDot';
import { formatBytes } from '../../../../utils/format';
import ViewFrame from './ViewFrame.jsx';
import { typeText } from './graphView.js';
import { formatCount, plural, useLoad } from './viewUtils.js';
import { getDatasets, getStages, validatePackage } from '../../api.js';
import { apiService } from '../../../../services/api.jsx';

const TRAINING_STAGE = 'training';

function Card({ title, tag, color, rows, children }) {
  return (
    <Paper variant="outlined" sx={{ borderRadius: '12px', overflow: 'hidden', minWidth: 0 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.75, py: 1.25, borderBottom: 1, borderColor: 'divider' }}>
        <Box sx={{ width: 9, height: 9, borderRadius: '2px', bgcolor: color }} />
        <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{title}</Typography>
        <Box sx={{ flex: 1 }} />
        <Typography variant="caption" color="text.secondary">{tag}</Typography>
      </Box>
      <Box sx={{ px: 1.75, py: 1.25, display: 'flex', flexDirection: 'column', gap: 0.75 }}>
        {rows.map(([k, v]) => (
          <Box key={k} sx={{ display: 'flex', justifyContent: 'space-between', gap: 1.25 }}>
            <Typography variant="caption" color="text.secondary">{k}</Typography>
            <Typography sx={{ fontFamily: 'monospace', fontSize: 11, textAlign: 'right', wordBreak: 'break-word' }}>{v}</Typography>
          </Box>
        ))}
        {children}
      </Box>
    </Paper>
  );
}

/** "Conv2d × 2 · ReLU" from the node labels of a definition (client-side summary, d21). */
const blocksOf = (def, catalog) => {
  const counts = new Map();
  (def?.nodes || []).forEach((n) => {
    const label = catalog?.byId?.[n.op]?.label || n.op;
    counts.set(label, (counts.get(label) || 0) + 1);
  });
  return [...counts].map(([l, c]) => (c > 1 ? `${l} × ${c}` : l)).join(' · ') || '—';
};

const ports = (map) => Object.entries(map || {}).map(([k, t]) => `${k}: ${typeText(t)}`).join(', ') || '—';

/** Fields of a stage that apply to graph models, with their default values (read-only). */
const graphFields = (stage) =>
  [...(stage?.fields || []), ...(stage?.advancedFields || [])].filter(
    (f) => f.key !== 'model_type' && (!f.showWhen?.model_type || f.showWhen.model_type.includes('graph')) && f.default !== undefined && f.default !== null && f.default !== '',
  );

export default function PackageOverview({ onClose, pkg, catalog, onOpenDefinition }) {
  const roles = Object.entries(pkg.submodels || {});
  const pkgKey = useMemo(() => JSON.stringify(pkg), [pkg]);
  const reports = useLoad(
    () => Promise.all(roles.map(([, sub]) => validatePackage(pkg, { definition: sub.definition }).catch(() => null))),
    pkgKey,
  );
  const datasets = useLoad(getDatasets, 'datasets');
  const stages = useLoad(getStages, 'stages');
  const [datasetId, setDatasetId] = useState('');
  const details = useLoad(() => apiService.request(`/datasets/${encodeURIComponent(datasetId)}/details`), datasetId || null);

  const list = Array.isArray(datasets.data) ? datasets.data : datasets.data?.datasets || [];
  const stage = (stages.data?.stages || []).find((s) => s.id === TRAINING_STAGE);
  const errors = (reports.data || []).reduce((n, r) => n + (r?.counts?.errors || 0), 0);
  const allValid = reports.data && errors === 0;
  const dataset = list.find((d) => d.id === datasetId);

  return (
    <ViewFrame
      onClose={onClose}
      title={`Package overview · ${pkg.name}`}
      subtitle={`${plural(roles.length, 'submodel')} · ${plural(Object.keys(pkg.definitions || {}).length, 'definition')}`}
      actions={
        <>
          <ToggleButtonGroup
            size="small"
            exclusive
            value="overview"
            onChange={(_, v) => v && v !== 'overview' && onOpenDefinition(v)}
            sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12, textTransform: 'none' } }}
          >
            <ToggleButton value="overview">Overview</ToggleButton>
            {roles.map(([role, sub]) => <ToggleButton key={role} value={sub.definition}>{role}</ToggleButton>)}
          </ToggleButtonGroup>
          {reports.data && <StatusDot status={allValid ? 'completed' : 'failed'} label={allValid ? 'All submodels valid' : `${plural(errors, 'error')}`} />}
        </>
      }
    >
      <Box sx={{ flex: 1, overflow: 'auto', p: 3, bgcolor: 'action.hover', display: 'flex', flexDirection: 'column', gap: 2.5 }}>
        <Box sx={{ display: 'flex', gap: 2, alignItems: 'stretch', flexWrap: 'wrap' }}>
          {roles.map(([role, sub], i) => {
            const r = reports.data?.[i];
            return (
              <Box key={role} sx={{ display: 'flex', gap: 2, alignItems: 'flex-start', flex: '1 1 280px', maxWidth: 420 }}>
                {i > 0 && <ArrowForward sx={{ color: 'text.disabled', mt: 6 }} />}
                <Box sx={{ flex: 1, minWidth: 0 }}>
                  <Card
                    title={role}
                    tag={`submodel · ${sub.definition}`}
                    color={role === 'objective' ? 'warning.main' : 'primary.main'}
                    rows={[
                      ['in', r ? ports(r.inputs) : '…'],
                      ['out', r ? ports(r.outputs) : '…'],
                      ['blocks', blocksOf(pkg.definitions[sub.definition], catalog)],
                      ['params', r?.summary ? formatCount(r.summary.parameters) : '…'],
                      ['status', r ? (r.valid ? 'valid' : plural(r.counts?.errors || 0, 'error')) : '…'],
                    ]}
                  />
                </Box>
              </Box>
            );
          })}
        </Box>

        <Box sx={{ maxWidth: 420 }}>
          <Card title="Training data" tag="dataset" color="secondary.main" rows={dataset ? [['dataset', dataset.name || dataset.id], ['kind', dataset.kind || '—'], ...(details.data?.exists ? [['files', String(details.data.file_count ?? '—')], ['size', formatBytes(details.data.size_bytes)]] : [])] : []}>
            {list.length ? (
              <TextField select size="small" label="Dataset" value={datasetId} onChange={(e) => setDatasetId(e.target.value)} sx={{ mt: 0.5 }}>
                {list.map((d) => <MenuItem key={d.id} value={d.id}>{d.name || d.id}</MenuItem>)}
              </TextField>
            ) : (
              <Typography variant="caption" color="text.secondary">
                {datasets.loading ? 'Loading datasets…' : <>No datasets in this project. <Link component={RouterLink} to="/datasets">Add one</Link></>}
              </Typography>
            )}
          </Card>
        </Box>

        <Paper variant="outlined" sx={{ borderStyle: 'dashed', borderRadius: '12px', p: 2, display: 'flex', flexDirection: 'column', gap: 1, bgcolor: 'background.paper' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <LockOutlined sx={{ fontSize: 15, color: 'text.secondary' }} />
            <Typography sx={{ fontSize: 13, fontWeight: 600 }}>Training side · {stage?.name || 'training stage'}</Typography>
            <Typography variant="caption" color="text.secondary">not editable here; defaults of the stage</Typography>
            <Box sx={{ flex: 1 }} />
            <Button size="small" component={RouterLink} to="/dashboard?tab=builder">Edit in Pipeline Canvas</Button>
          </Box>
          {stages.error && <Alert severity="error">{stages.error}</Alert>}
          <Box sx={{ display: 'flex', gap: 3, rowGap: 0.75, flexWrap: 'wrap' }}>
            {graphFields(stage).map((f) => (
              <Typography key={f.key} sx={{ fontSize: 12 }}>
                <Box component="span" sx={{ color: 'text.secondary', mr: 0.75 }}>{f.label}</Box>
                {(f.options || []).find((o) => (o.value ?? o) === f.default)?.label ?? String(f.default)}
              </Typography>
            ))}
          </Box>
        </Paper>
      </Box>
    </ViewFrame>
  );
}
