// Why a run failed (d21 "FailedRun", /runs/:executionId/failure?step=<node>): the steps, the error with its likely
// cause and a log excerpt, the step's GPU memory over time, suggested fixes and the machine at failure.
import { Alert, Box, Button, LinearProgress, Paper, Typography } from '@mui/material';
import { Link as RouterLink, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatusDot, ToolbarActions } from '../../../components/ui';
import ActionNotice from '../../../components/ui/ActionNotice';
import KeyValueList from '../../../components/ui/KeyValueList';
import ScreenHeader from '../../../components/ui/ScreenHeader';
import StepStrip from '../../../components/ui/StepStrip';
import XYChart from '../../../components/ui/XYChart';
import useApiData from '../../../hooks/useApiData';
import usePlannedAction from '../../../hooks/usePlannedAction';
import { isPreview } from '../../../services/contractPreview';
import { formatDuration, formatTime } from '../../../utils/format';
import { getFailure, getResources, listRuns, rerun } from '../api';
import { secondsBetween } from '../time';

// The button of each fix action (the contract's SuggestedFix.action values).
const FIX_BUTTON = { rerun: 'Retry', edit_recipe: 'Edit Recipe', open_checkpoints: 'Open Checkpoints' };
const LINE_COLOR = { error: '#FFD5D2', warning: '#FFD60A' };

export default function FailedRun() {
  const { executionId } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const runs = useApiData(() => listRuns(100), 'runs');
  const run = (runs.data || []).find((r) => r.execution_id === executionId);
  const nodeId = params.get('step') || run?.steps?.find((s) => s.status === 'failed')?.node_id || null;
  const failure = useApiData(() => nodeId && getFailure(executionId, nodeId), `fail|${executionId}|${nodeId}`);
  const usage = useApiData(() => nodeId && getResources(executionId, nodeId), `res|${executionId}|${nodeId}`);
  const action = usePlannedAction();
  const f = failure.data;
  const u = usage.data;

  const applyFix = async (fix) => {
    if (fix.action === 'open_checkpoints') { navigate(`/runs/${encodeURIComponent(executionId)}/checkpoints`); return; }
    if (fix.action === 'edit_recipe') { navigate('/recipes'); return; }
    const res = await action.run(() => rerun(executionId, fix.rerun), 'Re-run started.');
    if (res?.execution_id) navigate('/dashboard?tab=runs');
  };
  const primary = f?.suggested_fixes.find((x) => x.primary);

  if (!runs.loading && !nodeId) return <Alert severity="info">This run has no failed step.</Alert>;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(f) || isPreview(u)} />
        <Button variant="outlined" size="small" component={RouterLink} to="/dashboard?tab=logs">Open Full Logs</Button>
        <Button variant="outlined" size="small" disabled={!f} onClick={() => navigator.clipboard?.writeText(`${f.error_type}: ${f.message}`)}>Copy Error</Button>
        {primary && <Button variant="contained" size="small" disabled={action.busy} onClick={() => applyFix(primary)}>{primary.title}</Button>}
      </ToolbarActions>

      <ScreenHeader
        back={{ to: '/dashboard?tab=runs', label: 'Runs' }}
        title={run?.pipeline_name || executionId}
        subtitle={run ? `Started ${formatTime(run.started_at)} · stopped after ${formatDuration(secondsBetween(run.started_at, run.ended_at))}` : null}
        status={<StatusDot status="failed" />}
      />
      <ActionNotice notice={action.notice} onClose={action.clear} />
      {(runs.loading || failure.loading) && <LinearProgress />}
      {failure.error && <Alert severity="error">{failure.error}</Alert>}

      {run && (
        <StepStrip steps={run.steps.map((s) => ({
          key: s.node_id, name: s.name, status: s.status,
          sub: s.node_id === nodeId && f ? `failed${f.failed_at.epoch != null ? ` · epoch ${f.failed_at.epoch}` : ''}${f.failed_at.step != null ? `, step ${f.failed_at.step}` : ''}` : s.status,
        }))} />
      )}

      {f && (
        <>
          <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.25fr) minmax(0, 1fr)' } }}>
            <Panel title={<Box component="span" sx={{ color: 'error.main' }}>{f.title}</Box>} sx={{ borderColor: 'error.light' }}>
              {f.explanation && (
                <Typography sx={{ fontSize: 12, lineHeight: 1.5, mb: 1 }}><b>Likely cause:</b> {f.explanation}</Typography>
              )}
              <Typography variant="caption" color="text.secondary" component="div" sx={{ mb: 1 }}>
                {f.error_type} after {formatDuration(f.failed_at.elapsed_seconds)}
              </Typography>
              <Box component="pre" sx={{ m: 0, py: 1, bgcolor: '#1D1D1F', color: '#E5E5EA', borderRadius: '8px', fontSize: 11.5, overflowX: 'auto', fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace' }}>
                {f.log_excerpt.map((l) => (
                  <Box key={l.line} sx={{ px: 1.25, color: LINE_COLOR[l.level] || 'inherit', bgcolor: l.level === 'error' ? 'rgba(255,69,58,0.28)' : 'transparent' }}>
                    <Box component="span" sx={{ color: '#8E8E93' }}>{l.line}  </Box>{l.message}
                  </Box>
                ))}
              </Box>
            </Panel>
            <Panel title="GPU memory during the step">
              {u ? (
                <XYChart
                  series={[{ id: 'gpu', label: 'Allocated', points: u.samples.filter((p) => p.gpu_memory_gb != null).map((p, i) => ({ x: p.step ?? i, y: p.gpu_memory_gb, tip: `${p.step != null ? `step ${p.step}` : formatTime(p.t)}: ${p.gpu_memory_gb} GB` })) }]}
                  refLines={u.limits.gpu_memory_gb ? [{ y: u.limits.gpu_memory_gb, label: `${u.limits.gpu_memory_gb} GB limit` }] : []}
                  markers={u.markers.map((m) => ({ x: m.step, label: m.label }))}
                  yFormat={(v) => `${v} GB`}
                  xTicks={u.markers.map((m) => ({ value: m.step, label: m.label }))}
                  ariaLabel="GPU memory by step, with the device limit"
                />
              ) : <Typography variant="body2" color="text.secondary">{usage.error || 'No resource samples.'}</Typography>}
            </Panel>
          </Box>
          <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.25fr) minmax(0, 1fr)' } }}>
            <Panel title="Suggested fixes" bodySx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
              {f.suggested_fixes.map((fix) => (
                <Paper key={fix.id} variant="outlined" sx={{ p: 1.25, display: 'flex', alignItems: 'center', gap: 1.5, borderRadius: '8px' }}>
                  <Box sx={{ flexGrow: 1 }}>
                    <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{fix.title}</Typography>
                    <Typography variant="caption" color="text.secondary">{fix.description}</Typography>
                  </Box>
                  <Button size="small" variant="outlined" disabled={action.busy} onClick={() => applyFix(fix)}>{FIX_BUTTON[fix.action] || fix.action}</Button>
                </Paper>
              ))}
            </Panel>
            <Panel title="Machine at failure">
              <KeyValueList rows={f.machine.map((m) => [m.label, m.value])} />
            </Panel>
          </Box>
        </>
      )}
    </Box>
  );
}
