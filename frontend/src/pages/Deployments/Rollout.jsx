// Staged rollout of a new model version onto a deployment (d21 "Rollout"): traffic split, stage plan, guardrails
// with automatic rollback, latency and errors per version; pause, roll back or promote to the next stage.
import { useCallback, useState } from 'react';
import { Alert, Box, Button, Chip, Typography } from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatTile, StatusDot, ToolbarActions } from '../../components/ui';
import MasterList from '../../components/ui/MasterList';
import PageHeading from '../../components/ui/PageHeading';
import LineChart from '../../components/ui/LineChart';
import ChartLegend from '../../components/ui/ChartLegend';
import { stateTone } from '../../components/ui/stateTone';
import { statusLabel } from '../../components/ui/status';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { runAction } from '../../utils/plannedAction';
import { chartPoints, keyLabel, niceMax, shortDeploymentId } from '../../utils/metricFormat';
import { formatDuration } from '../../utils/format';
import { controlRollout, getRollout, getRolloutMetrics, listRollouts } from './api';
import NewRolloutDialog from './NewRolloutDialog';

const clock = (iso) => new Date(iso).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });

const stageText = (st, i, stages) => {
  if (st.status === 'current') {
    const ran = st.started_at ? formatDuration((Date.now() - new Date(st.started_at).getTime()) / 1000) : '';
    return `Now${ran ? ` · ${ran} of ${formatDuration(st.soak_minutes * 60)}` : ''}`;
  }
  if (st.note) return st.note;
  const next = stages.findIndex((s) => s.status === 'current') + 1 === i;
  const soak = st.soak_minutes ? `${formatDuration(st.soak_minutes * 60)} soak` : 'final';
  return st.status === 'done' ? 'Done' : `${next ? 'Next · ' : ''}${soak}`;
};

function RolloutDetail({ rolloutId, listPreview }) {
  const [notice, setNotice] = useState(null);
  const loader = useCallback(() => getRollout(rolloutId), [rolloutId]);
  const seriesLoader = useCallback(() => getRolloutMetrics(rolloutId, 'latency_p95_ms'), [rolloutId]);
  const { data, error, reload } = useApiData(loader);
  const preview = isPreview(data);
  const series = useApiData(seriesLoader);

  const act = async (action, done) => {
    if (action === 'rollback' && !window.confirm('Roll back? All traffic returns to the baseline version.')) return;
    setNotice(await runAction(() => controlRollout(rolloutId, action), done));
    reload();
  };

  const s = data?.summary;
  const live = s && (s.status === 'running' || s.status === 'paused');
  const toolbar = (
    <ToolbarActions>
      <PreviewBadge show={listPreview || preview || isPreview(series.data)} />
      {s && <Chip size="small" variant="outlined" label={keyLabel(s.strategy)} />}
      {live && (s.status === 'paused'
        ? <Button size="small" variant="outlined" onClick={() => act('resume', 'Rollout resumed.')}>Resume</Button>
        : <Button size="small" variant="outlined" onClick={() => act('pause', 'Rollout paused.')}>Pause</Button>)}
      {live && <Button size="small" variant="outlined" color="error" onClick={() => act('rollback', 'Rolled back.')}>Roll Back</Button>}
      {live && data.next_action && (
        <Button size="small" variant="contained" onClick={() => act('promote', 'Promoted to the next stage.')}>
          {data.next_action === 'complete' ? 'Complete Rollout' : `Promote to ${data.next_percent}%`}
        </Button>
      )}
    </ToolbarActions>
  );
  if (error) return <>{toolbar}<Alert severity="error">{error}</Alert></>;
  if (!data) return toolbar;
  const base = `v${s.baseline_version}`;
  const cand = `v${s.candidate_version}`;
  const lines = series.data
    ? [{ key: 'baseline', label: base, points: chartPoints(series.data.baseline) },
      { key: 'candidate', label: cand, points: chartPoints(series.data.candidate) }]
    : [];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, minWidth: 0 }}>
      {toolbar}
      <PageHeading
        title={`Rollout · ${s.model_name} ${cand} → ${shortDeploymentId(s.deployment_id)}`}
        subtitle={`Started ${clock(s.started_at)}${s.started_by ? ` by ${s.started_by}` : ''} · replaces ${base}`}
      >
        <StatusDot tone={stateTone(s.status)} label={statusLabel(s.status)} />
      </PageHeading>
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      <Panel title="Traffic split" actions={<ChartLegend series={[
        { label: `${cand} ${s.candidate_percent}%`, color: 'warning.main' },
        { label: `${base} ${100 - s.candidate_percent}%`, color: 'primary.main' },
      ]} />}>
        <Box sx={{ display: 'flex', height: 12, borderRadius: 6, overflow: 'hidden', gap: '2px' }}
             role="img" aria-label={`${cand} ${s.candidate_percent}%, ${base} ${100 - s.candidate_percent}%`}>
          <Box sx={{ width: `${s.candidate_percent}%`, bgcolor: 'warning.main' }} />
          <Box sx={{ flexGrow: 1, bgcolor: 'primary.main' }} />
        </Box>
        <Box sx={{ display: 'flex', gap: 1, mt: 1.5 }}>
          {data.stages.map((st, i) => (
            <Box key={st.percent} sx={{
              flex: '1 1 0', display: 'flex', flexDirection: 'column', gap: 0.375, px: 1.25, py: 1, borderRadius: '8px',
              border: st.status === 'current' ? 2 : 1, borderColor: st.status === 'current' ? 'warning.main' : 'divider',
            }}>
              <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{st.percent}%</Typography>
              {st.status === 'current'
                ? <StatusDot tone="warning" label={stageText(st, i, data.stages)} size="small" />
                : <Typography variant="caption">{stageText(st, i, data.stages)}</Typography>}
            </Box>
          ))}
        </Box>
      </Panel>

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1fr) minmax(0, 1.4fr)' } }}>
        <Panel title="Guardrails">
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
            {data.guardrails.map((g) => (
              <Box key={g.metric} sx={{ border: 1, borderColor: 'divider', borderRadius: '8px', px: 1.25, py: 1 }}>
                <Box sx={{ display: 'flex', alignItems: 'center' }}>
                  <Typography sx={{ fontSize: 12, fontWeight: 600, flexGrow: 1 }}>{g.label}</Typography>
                  <StatusDot tone={stateTone(g.status)} label={statusLabel(g.status)} size="small" />
                </Box>
                <Typography variant="caption">{g.detail}</Typography>
              </Box>
            ))}
            <Alert severity="warning" icon={false}>
              Automatic rollback: if any guardrail fails for {data.rollback_after_minutes} minutes, all traffic returns to {base}.
            </Alert>
          </Box>
        </Panel>
        <Panel title="Latency p95">
          <LineChart unit=" ms" ariaLabel={`p95 latency of ${base} and ${cand} since the rollout started`} series={lines}
                     yMax={niceMax(lines.flatMap((l) => l.points.map((p) => p.value)))} />
          <Box sx={{ display: 'grid', gap: 1.25, mt: 1.5, gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))' }}>
            {data.tiles.map((t) => <StatTile key={t.key} label={t.label} value={t.display} hint={t.detail} />)}
          </Box>
        </Panel>
      </Box>
    </Box>
  );
}

export default function Rollout() {
  const navigate = useNavigate();
  const { deploymentId, rolloutId } = useParams();
  const [creating, setCreating] = useState(false);
  const loader = useCallback(() => listRollouts(deploymentId), [deploymentId]);
  const list = useApiData(loader);
  const rollouts = list.data?.items || [];
  const selected = rolloutId || rollouts[0]?.rollout_id || null;
  const base = `/deployments/${encodeURIComponent(deploymentId)}`;

  return (
    <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '250px minmax(0, 1fr)' }, maxWidth: 1400 }}>
      {!selected && <ToolbarActions><PreviewBadge show={isPreview(list.data)} /></ToolbarActions>}
      <MasterList
        title="Rollouts"
        loading={list.loading}
        actions={(
          <>
            <Button size="small" onClick={() => navigate(base)}>Deployment</Button>
            <Button size="small" onClick={() => setCreating(true)}>New…</Button>
          </>
        )}
        items={rollouts.map((r) => ({
          id: r.rollout_id,
          primary: `v${r.baseline_version} → v${r.candidate_version} · ${keyLabel(r.strategy)}`,
          secondary: <StatusDot tone={stateTone(r.status)} label={`${statusLabel(r.status)} · ${r.candidate_percent}%`} size="small" />,
        }))}
        selectedId={selected}
        onSelect={(id) => navigate(`${base}/rollouts/${encodeURIComponent(id)}`)}
        empty="No rollouts yet. Start one to move traffic to a new version in stages."
      />
      {list.error && <Alert severity="error">{list.error}</Alert>}
      {selected && <RolloutDetail key={selected} rolloutId={selected} listPreview={isPreview(list.data)} />}
      <NewRolloutDialog deploymentId={deploymentId} open={creating} onClose={() => setCreating(false)} />
    </Box>
  );
}
