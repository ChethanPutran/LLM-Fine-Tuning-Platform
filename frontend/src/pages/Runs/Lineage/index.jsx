// Lineage and reproducibility (d21 "Lineage", /lineage?uri=<artifact>): the chain from what an artifact was made from
// to what was made from it, the producing run's reproducibility record and checks, and the comparison with a re-run.
import { useState } from 'react';
import { Alert, Box, Button, LinearProgress, Typography } from '@mui/material';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../../components/ui';
import ActionNotice from '../../../components/ui/ActionNotice';
import CheckList from '../../../components/ui/CheckList';
import ComparisonTable from '../../../components/ui/ComparisonTable';
import KeyValueList from '../../../components/ui/KeyValueList';
import ScreenHeader from '../../../components/ui/ScreenHeader';
import ToolbarSelect from '../../../components/ui/ToolbarSelect';
import useApiData from '../../../hooks/useApiData';
import usePlannedAction from '../../../hooks/usePlannedAction';
import { isPreview } from '../../../services/contractPreview';
import { formatTime } from '../../../utils/format';
import { compareRuns, downloadAuditBundle, getLineage, getRecord, listArtifacts, rerun } from '../api';
import { lineageChain, producingRun } from './chain';
import LineageChain from './LineageChain';

const INPUT_LABEL = {
  model_graph: 'Model graph', recipe: 'Recipe', dataset: 'Dataset', container_image: 'Container image',
  package_lock: 'Package lock', code_commit: 'Code commit',
};
const CHECK_RESULT = { good: 'Good', warning: 'Warning', failed: 'Failed' };
const signed = (v) => (v == null ? '—' : `${v > 0 ? '+' : v < 0 ? '−' : '±'}${Math.abs(v).toFixed(3)}`);

export default function Lineage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const models = useApiData(() => listArtifacts('model_path').then((d) => d?.artifacts || []), 'models');
  const uri = params.get('uri') || models.data?.[0]?.uri || null;
  const graph = useApiData(() => uri && getLineage(uri), `lin|${uri}`);
  const runId = producingRun(graph.data, uri);
  const record = useApiData(() => runId && getRecord(runId), `rec|${runId}`);
  const rec = record.data;
  const other = rec?.reruns?.[0]?.execution_id || null;
  const comparison = useApiData(() => runId && other && compareRuns(runId, other), `cmp|${runId}|${other}`);
  const action = usePlannedAction();
  const [copied, setCopied] = useState(false);

  const chain = uri ? lineageChain(graph.data, uri) : [];
  const open = (n) => {
    if (n.kind === 'run') navigate(`/runs/${encodeURIComponent(n.execution_id)}/checkpoints`);
    else setParams({ uri: n.uri });
  };
  const cmp = comparison.data;
  const preview = [record, comparison].some((r) => isPreview(r.data));

  const recordRows = rec ? [
    ...rec.inputs.map((i) => [INPUT_LABEL[i.kind] || i.kind, `${i.label}${i.sha256 ? ` · sha256:${i.sha256}` : ''}`]),
    ['Seeds', Object.entries(rec.seeds).map(([k, v]) => `${k.replace(/_/g, ' ')} ${v}`).join(' · ')],
    ['Deterministic mode', `${rec.deterministic ? 'On' : 'Off'} (cuDNN benchmark ${rec.cudnn_benchmark ? 'on' : 'off'})`],
    ['Hardware', rec.hardware],
    ['Software', Object.entries(rec.software).map(([k, v]) => `${k} ${v}`).join(' · ')],
    ['Started by', `${rec.started_by ? `${rec.started_by.name} · ` : ''}${formatTime(rec.started_at)}`],
  ] : [];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        <ToolbarSelect
          ariaLabel="Model" value={uri} minWidth={240} onChange={(v) => setParams({ uri: v })}
          options={(models.data || []).map((m) => ({ id: m.uri, label: `${m.pipeline_name} · ${m.step_name}` }))}
        />
        <Button variant="outlined" size="small" disabled={!runId || action.busy} onClick={() => action.run(() => downloadAuditBundle(runId), null)}>
          Export Audit Bundle…
        </Button>
        <Button
          variant="contained" size="small" disabled={!runId || action.busy}
          onClick={() => action.run(() => rerun(runId, { overrides: {}, deterministic: true, resume_from: null, reuse_completed_steps: false }), 'Deterministic re-run started.')}
        >
          Re-run with Determinism
        </Button>
      </ToolbarActions>
      <ScreenHeader title="Lineage and reproducibility" subtitle={uri ? `Everything that produced ${chain.find((c) => c.selected)?.label || uri} and what was made from it` : null} />
      <ActionNotice notice={action.notice} onClose={action.clear} />
      {(models.loading || graph.loading) && <LinearProgress />}
      {graph.error && <Alert severity="error">{graph.error}</Alert>}
      {!models.loading && !uri && <Alert severity="info">No trained model yet. Lineage appears here once a run stores a model.</Alert>}

      {uri && (
        <Panel title="Lineage" actions={<Typography variant="caption" color="text.secondary">newest on the left · open a card to follow it</Typography>}>
          <LineageChain items={chain} onOpen={open} />
        </Panel>
      )}

      {rec && (
        <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.3fr) minmax(0, 1fr)' }, alignItems: 'start' }}>
          <Panel
            title={`Run record · #${rec.run_number}`}
            actions={(
              <Button size="small" onClick={() => { navigator.clipboard?.writeText(JSON.stringify(rec, null, 2)); setCopied(true); }}>
                {copied ? 'Copied' : 'Copy as JSON'}
              </Button>
            )}
          >
            <KeyValueList labelWidth={150} rows={recordRows} />
          </Panel>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            <Panel title="Reproducibility checks">
              <CheckList items={rec.checks.map((c) => ({ id: c.id, status: c.status, title: c.title, detail: c.detail, result: CHECK_RESULT[c.status] }))} />
            </Panel>
            {cmp && (
              <Panel title={`Earlier re-run · #${cmp.other_run_number}`} bodySx={{ px: 0 }}>
                <ComparisonTable
                  ariaLabel="Metrics of the run and its re-run"
                  labelHeader="Metric"
                  columns={[{ key: 'a', label: `#${cmp.run_number}` }, { key: 'b', label: `#${cmp.other_run_number}` }, { key: 'd', label: 'Diff' }]}
                  rows={cmp.metrics.map((m) => ({ key: m.name, label: m.label, values: { a: m.value?.toFixed(3), b: m.other_value?.toFixed(3), d: signed(m.diff) } }))}
                />
                <Typography sx={{ fontSize: 12, px: 2, pt: 1, color: cmp.matched ? 'success.main' : 'warning.main' }}>
                  {cmp.matched ? '●' : '▲'} {cmp.matched ? 'Matched' : 'Differs'} within tolerance (±{cmp.tolerance})
                </Typography>
              </Panel>
            )}
          </Box>
        </Box>
      )}
      {record.error && <Alert severity="warning">{record.error}</Alert>}
    </Box>
  );
}
