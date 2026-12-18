// Checkpoints of a run (d21 "Checkpoints", /runs/:executionId/checkpoints): the tracked metric by epoch with kept,
// pruned and best marked, every checkpoint with resume, promote and download, and the retention summary.
import { useState } from 'react';
import { Alert, Box, Button, LinearProgress, Link, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatusDot, ToolbarActions } from '../../../components/ui';
import ActionNotice from '../../../components/ui/ActionNotice';
import KeyValueList from '../../../components/ui/KeyValueList';
import MeterRow from '../../../components/ui/MeterRow';
import ScreenHeader from '../../../components/ui/ScreenHeader';
import XYChart from '../../../components/ui/XYChart';
import useApiData from '../../../hooks/useApiData';
import usePlannedAction from '../../../hooks/usePlannedAction';
import { isPreview } from '../../../services/contractPreview';
import { formatBytes } from '../../../utils/format';
import { downloadArtifact, getCheckpoints, promoteCheckpoint, rerun, saveRetention } from '../api';
import PromoteDialog from './PromoteDialog';
import RetentionDialog from './RetentionDialog';

const fmt = (v) => (typeof v === 'number' ? v.toFixed(3) : '—');

export default function Checkpoints() {
  const { executionId } = useParams();
  const navigate = useNavigate();
  const list = useApiData(() => getCheckpoints(executionId), `ck|${executionId}`);
  const action = usePlannedAction();
  const [dialog, setDialog] = useState(null);
  const c = list.data;

  if (list.error) return <Alert severity="error">{list.error}</Alert>;
  if (!c) return <LinearProgress />;

  const items = [...c.items].sort((a, b) => (b.epoch ?? b.step) - (a.epoch ?? a.step));
  const metricKeys = [...new Set(c.items.flatMap((i) => Object.keys(i.metrics)))];
  const ordered = [...c.items].sort((a, b) => (a.epoch ?? a.step) - (b.epoch ?? b.step));
  const xOf = (i) => i.epoch ?? i.step;
  const best = c.items.find((i) => i.id === c.best_checkpoint_id);
  const r = c.retention;

  const resume = async (ck) => {
    const res = await action.run(
      () => rerun(executionId, { overrides: {}, deterministic: false, resume_from: { node_id: c.node_id, checkpoint_id: ck.id }, reuse_completed_steps: true }),
      'Re-run started from this checkpoint.',
    );
    if (res?.execution_id) navigate('/dashboard?tab=runs');
  };
  const download = (ck) => action.run(() => downloadArtifact(ck.uri, `checkpoint-${ck.epoch ?? ck.step}`), null);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(c)} />
        <Typography variant="caption" color="text.secondary">Storage used {formatBytes(c.storage_used_bytes)}</Typography>
        <Button variant="outlined" size="small" onClick={() => setDialog({ kind: 'retention' })}>Retention…</Button>
      </ToolbarActions>
      <ScreenHeader back={{ to: '/dashboard?tab=runs', label: `Run #${c.run_number}` }} title="Checkpoints" subtitle={c.summary} />
      <ActionNotice notice={action.notice} onClose={action.clear} />

      <Panel
        title={`${c.metric} by ${ordered.some((i) => i.epoch != null) ? 'epoch' : 'step'}`}
        actions={(
          <Box sx={{ display: 'flex', gap: 1.5 }}>
            <StatusDot size="small" status="running" label="Kept" />
            <StatusDot size="small" status="pending" label="Pruned" />
            <StatusDot size="small" status="completed" label="Best" />
          </Box>
        )}
      >
        <XYChart
          series={[{
            id: 'metric', label: c.metric, dots: true,
            points: ordered.filter((i) => typeof i.metrics[c.metric] === 'number').map((i) => {
              const isBest = i.id === c.best_checkpoint_id;
              const kept = i.state === 'kept';
              return {
                x: xOf(i), y: i.metrics[c.metric],
                r: isBest ? 6 : kept ? 4.5 : 3.5,
                fill: isBest ? 'success' : kept ? 'info' : 'background.paper',
                stroke: isBest || kept ? 'background.paper' : 'text.disabled',
                tip: `${i.epoch != null ? `Epoch ${i.epoch}` : `Step ${i.step}`}: ${c.metric} ${fmt(i.metrics[c.metric])} · ${isBest ? 'best, ' : ''}${i.state}`,
              };
            }),
          }]}
          xTicks={ordered.length ? [ordered[0], ordered[ordered.length - 1]].map((i) => ({ value: xOf(i), label: i.epoch != null ? `epoch ${i.epoch}` : `step ${i.step}` })) : undefined}
          ariaLabel={best ? `${c.metric} by epoch; best ${fmt(best.metrics[c.metric])} at epoch ${best.epoch}` : `${c.metric} by epoch`}
        />
      </Panel>

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1fr) 280px' }, alignItems: 'start' }}>
        <Panel title="Checkpoints" bodySx={{ px: 0, pb: 0.5 }}>
          <Table size="small" aria-label="Checkpoints">
            <TableHead>
              <TableRow>
                <TableCell>Epoch</TableCell>
                <TableCell align="right">Step</TableCell>
                {metricKeys.map((m) => <TableCell key={m} align="right">{m}</TableCell>)}
                <TableCell align="right">Size</TableCell>
                <TableCell>State</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {items.map((i) => {
                const isBest = i.id === c.best_checkpoint_id;
                const kept = i.state === 'kept';
                return (
                  <TableRow key={i.id} selected={isBest} sx={{ '& td': { color: kept ? 'text.primary' : 'text.secondary' } }}>
                    <TableCell>{i.epoch ?? '—'}{isBest ? ' · best' : i.is_last ? ' · last' : ''}</TableCell>
                    <TableCell align="right">{i.step.toLocaleString()}</TableCell>
                    {metricKeys.map((m) => (
                      <TableCell key={m} align="right" sx={{ fontWeight: isBest && m === c.metric ? 700 : 400 }}>{fmt(i.metrics[m])}</TableCell>
                    ))}
                    <TableCell align="right">{i.size_bytes != null ? formatBytes(i.size_bytes) : '—'}</TableCell>
                    <TableCell><StatusDot status={kept ? 'completed' : 'skipped'} label={kept ? 'Kept' : 'Pruned'} /></TableCell>
                    <TableCell sx={{ whiteSpace: 'nowrap' }}>
                      {kept && i.uri ? (
                        <Box sx={{ display: 'flex', gap: 1.25, fontSize: 12 }}>
                          <Link component="button" type="button" onClick={() => resume(i)} disabled={action.busy}>Resume from here</Link>
                          <Link component="button" type="button" onClick={() => setDialog({ kind: 'promote', checkpoint: i })}>Promote to model</Link>
                          <Link component="button" type="button" onClick={() => download(i)}>Download</Link>
                        </Box>
                      ) : <Typography variant="caption" color="text.secondary">weights deleted</Typography>}
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </Panel>
        <Panel title="Retention">
          <KeyValueList rows={[
            ['Policy', `best ${r.policy.keep_best} by ${r.policy.metric}${r.policy.keep_last ? ' + last' : ''}`],
            ['Kept', `${r.kept} · ${formatBytes(r.kept_bytes)}`],
            ['Pruned', `${r.pruned} · ${formatBytes(r.freed_bytes)} freed`],
            r.typical_size_bytes != null && ['Each checkpoint', `~ ${formatBytes(r.typical_size_bytes)}`],
            ['Includes', r.includes.join(', ')],
          ]} />
          {c.project_quota_bytes != null && (
            <Box sx={{ mt: 1.5 }}>
              <MeterRow label={null} height={8} value={c.project_used_bytes / c.project_quota_bytes} />
              <Typography variant="caption" color="text.secondary">
                {formatBytes(c.project_used_bytes)} of the project’s {formatBytes(c.project_quota_bytes)} checkpoint quota
              </Typography>
            </Box>
          )}
        </Panel>
      </Box>

      {dialog?.kind === 'retention' && (
        <RetentionDialog
          metrics={metricKeys}
          onClose={() => setDialog(null)}
          onSave={async (policy) => {
            setDialog(null);
            const { quota_bytes: _quota, ...body } = policy;
            if (await action.run(() => saveRetention(body), 'Retention saved; it applies to new runs.')) list.reload();
          }}
        />
      )}
      {dialog?.kind === 'promote' && (
        <PromoteDialog
          checkpoint={dialog.checkpoint}
          defaultNote={`${dialog.checkpoint.epoch != null ? `epoch ${dialog.checkpoint.epoch}` : `step ${dialog.checkpoint.step}`}, ${c.metric} ${fmt(dialog.checkpoint.metrics[c.metric])}`}
          onClose={() => setDialog(null)}
          onPromote={async (body) => {
            const ck = dialog.checkpoint;
            setDialog(null);
            await action.run(() => promoteCheckpoint(executionId, ck.id, body), (m) => `Registered as ${m.name || body.model_name} v${m.version}.`);
          }}
        />
      )}
    </Box>
  );
}
