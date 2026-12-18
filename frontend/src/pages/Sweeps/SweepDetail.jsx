// One sweep (d21 "Sweeps"): progress, best result and config, pruned trials, compute used, the first parameter
// against the objective, the best-so-far curve and the trial table; pause, resume, stop and train the best config.
import { Alert, Box, Button, LinearProgress, Link, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, StatTile, StatusDot, ToolbarActions } from '../../components/ui';
import ActionNotice from '../../components/ui/ActionNotice';
import ScreenHeader from '../../components/ui/ScreenHeader';
import XYChart from '../../components/ui/XYChart';
import useApiData from '../../hooks/useApiData';
import usePlannedAction from '../../hooks/usePlannedAction';
import { isPreview } from '../../services/contractPreview';
import { formatDuration } from '../../utils/format';
import { controlSweep, getSweep, getTrials, trainBest } from './api';
import { DIRECTION, STRATEGY, objectiveText, paramSummary, paramValue } from './format';

const LIVE = new Set(['running', 'paused', 'pending']);

export default function SweepDetail({ sweepId }) {
  const navigate = useNavigate();
  const sweep = useApiData(() => getSweep(sweepId), `sweep|${sweepId}`);
  const trials = useApiData(() => getTrials(sweepId), `trials|${sweepId}`);
  const action = usePlannedAction();
  const s = sweep.data;
  if (sweep.error) return <Alert severity="error">{sweep.error}</Alert>;
  if (!s) return <LinearProgress />;

  const list = [...(trials.data || [])].sort((a, b) => a.number - b.number);
  const done = s.trials_completed + s.trials_pruned + s.trials_failed;
  const space = s.search_space;
  // The scatter: the first continuous parameter against the objective; dot size from the first choice parameter.
  const xParam = space.find((p) => p.kind !== 'choice') || space[0];
  const sizeParam = space.find((p) => p.kind === 'choice' && p !== xParam);
  const sizes = sizeParam?.values || [];
  const scored = list.filter((t) => t.objective_value != null);
  const better = (a, b) => (s.objective.direction === 'maximize' ? Math.max(a, b) : Math.min(a, b));
  const bestCurve = scored.reduce((acc, t) => {
    const prev = acc.length ? acc[acc.length - 1].y : null;
    const y = prev == null ? t.objective_value : better(prev, t.objective_value);
    return [...acc, { x: t.number, y, tip: `after trial ${t.number}: ${objectiveText(y)}` }];
  }, []);

  const act = async (name) => {
    const res = await action.run(() => controlSweep(sweepId, name), `Sweep ${name === 'stop' ? 'stopped' : name === 'pause' ? 'paused' : 'resumed'}.`);
    if (res) sweep.reload();
  };
  const runBest = async () => {
    const res = await action.run(() => trainBest(sweepId), 'Training the best config.');
    if (res?.execution_id) navigate('/dashboard?tab=runs');
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(s) || isPreview(trials.data)} />
        <StatusDot status={s.status} label={`${s.status.charAt(0).toUpperCase()}${s.status.slice(1)} · ${done} of ${s.max_trials}`} />
        {LIVE.has(s.status) && (
          <>
            <Button variant="outlined" size="small" disabled={action.busy} onClick={() => act(s.status === 'paused' ? 'resume' : 'pause')}>
              {s.status === 'paused' ? 'Resume' : 'Pause'}
            </Button>
            <Button variant="outlined" size="small" color="error" disabled={action.busy} onClick={() => act('stop')}>Stop</Button>
          </>
        )}
        <Button variant="contained" size="small" disabled={action.busy || !s.best} onClick={runBest}>Train Best Config</Button>
      </ToolbarActions>
      <Box>
        <ScreenHeader
          back={{ to: '/sweeps', label: 'Sweeps' }}
          title={`Sweep “${s.name}”`}
          subtitle={`${STRATEGY[s.strategy] || s.strategy} · ${DIRECTION[s.objective.direction]} ${s.objective.label} · ${s.max_trials} trials, ${s.parallel_trials} in parallel`}
        />
        <LinearProgress variant="determinate" value={(100 * done) / (s.max_trials || 1)} sx={{ mt: 1, height: 3 }} />
      </Box>
      <ActionNotice notice={action.notice} onClose={action.clear} />

      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))' }}>
        <StatTile label={`Best ${s.objective.label}`} value={s.best ? objectiveText(s.best.value) : '—'} hint={s.best ? `trial ${s.best.trial_number}` : 'no finished trial yet'} />
        <StatTile label="Best config" value={<Box component="span" sx={{ fontSize: 14 }}>{s.best ? paramSummary(s.best.params, space) : '—'}</Box>} hint={s.best ? `found after ${s.best.trial_number} trials` : undefined} />
        <StatTile label="Stopped early" value={s.trials_pruned} hint={s.pruner.kind === 'median' ? `median pruning after epoch ${s.pruner.warmup_epochs}` : 'no pruning'} />
        <StatTile label="Compute used" value={`${s.compute_hours} h`} hint={s.eta_seconds ? `about ${formatDuration(s.eta_seconds)} left` : undefined} />
      </Box>

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'repeat(2, minmax(0, 1fr))' } }}>
        <Panel title={`${xParam?.label || 'Parameter'} vs ${s.objective.label}`} actions={sizeParam && <Typography variant="caption" color="text.secondary">dot size = {sizeParam.label}</Typography>}>
          <XYChart
            xLog={xParam?.kind === 'log_uniform'}
            series={[{
              id: 'trials', label: 'Trials', line: false, dots: true,
              points: scored.filter((t) => typeof t.params[xParam?.key] === 'number').map((t) => ({
                x: t.params[xParam.key], y: t.objective_value,
                r: sizeParam ? 3.5 + 2 * Math.max(0, sizes.indexOf(t.params[sizeParam.key])) : 4.5,
                fill: s.best?.trial_number === t.number ? 'success' : undefined,
                tip: `Trial ${t.number}: ${paramSummary(t.params, space)}, ${s.objective.label} ${objectiveText(t.objective_value)}`,
              })),
            }]}
            xTicks={xParam?.low != null && xParam?.high != null ? [
              { value: xParam.low, label: paramValue(xParam.low) }, { value: xParam.high, label: paramValue(xParam.high) },
            ] : undefined}
            xDomain={xParam?.low != null && xParam?.high != null ? [xParam.low, xParam.high] : undefined}
            ariaLabel={`${xParam?.label} against ${s.objective.label} for each trial`}
          />
        </Panel>
        <Panel title={`Best ${s.objective.label} so far`} actions={<Typography variant="caption" color="text.secondary">by trial</Typography>}>
          <XYChart series={[{ id: 'best', label: 'Best so far', points: bestCurve }]} ariaLabel={`Best ${s.objective.label} after each trial`} />
        </Panel>
      </Box>

      <Panel title="Trials" bodySx={{ px: 0, pb: 0.5 }}>
        <Table size="small" aria-label="Trials">
          <TableHead>
            <TableRow>
              <TableCell>Trial</TableCell>
              <TableCell>Status</TableCell>
              {space.map((p) => <TableCell key={p.key} align="right">{p.label}</TableCell>)}
              <TableCell align="right">Epochs</TableCell>
              <TableCell align="right">{s.objective.label}</TableCell>
              <TableCell />
            </TableRow>
          </TableHead>
          <TableBody>
            {[...list].sort((a, b) => (b.objective_value ?? -Infinity) - (a.objective_value ?? -Infinity)).map((t) => {
              const isBest = s.best?.trial_number === t.number;
              return (
                <TableRow key={t.number} selected={isBest}>
                  <TableCell>#{t.number}</TableCell>
                  <TableCell><StatusDot status={t.status === 'pruned' ? 'stopped' : t.status} label={t.status.charAt(0).toUpperCase() + t.status.slice(1)} /></TableCell>
                  {space.map((p) => <TableCell key={p.key} align="right">{p.key in t.params ? paramValue(t.params[p.key]) : '—'}</TableCell>)}
                  <TableCell align="right">{t.status === 'running' ? `${t.epochs_completed} / ${t.epochs_total}` : t.epochs_completed}</TableCell>
                  <TableCell align="right" sx={{ fontWeight: isBest ? 700 : 400 }}>{objectiveText(t.objective_value)}</TableCell>
                  <TableCell>{t.execution_id && <Link component={RouterLink} to="/dashboard?tab=runs" sx={{ fontSize: 12 }}>Open run</Link>}</TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </Panel>
    </Box>
  );
}
