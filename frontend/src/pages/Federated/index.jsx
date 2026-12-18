// Federated training (d21 "Federated", /federated; a preview): a job's sites, global accuracy by round, each site's
// contribution to the latest round, and its federated settings; pause and stop.
import { useState } from 'react';
import { Alert, Box, Button, Chip, LinearProgress, Paper, Typography } from '@mui/material';
import { Apartment, Lock } from '@mui/icons-material';
import { Panel, PreviewBadge, StatusDot, ToolbarActions } from '../../components/ui';
import ActionNotice from '../../components/ui/ActionNotice';
import ComparisonTable from '../../components/ui/ComparisonTable';
import KeyValueList from '../../components/ui/KeyValueList';
import ScreenHeader from '../../components/ui/ScreenHeader';
import ToolbarSelect from '../../components/ui/ToolbarSelect';
import XYChart from '../../components/ui/XYChart';
import useApiData from '../../hooks/useApiData';
import usePlannedAction from '../../hooks/usePlannedAction';
import { isPreview } from '../../services/contractPreview';
import { formatTime } from '../../utils/format';
import { controlJob, getContributions, getJob, getOptions, getRounds, listJobs, saveSettings } from './api';
import SettingsPanel from './SettingsPanel';

const SITE_STATUS = { connected: ['healthy', 'Connected'], slow: ['paused', 'Slow link'], disconnected: ['failed', 'Disconnected'] };
const CONTRIBUTION = { included: ['healthy', 'Included'], included_late: ['paused', 'Included, late'], excluded: ['failed', 'Excluded'] };
const LIVE = new Set(['running', 'paused', 'pending']);

export default function Federated() {
  const jobs = useApiData(listJobs);
  const options = useApiData(getOptions);
  const [picked, setPicked] = useState(null);
  const jobId = picked || jobs.data?.[0]?.id || null;
  const job = useApiData(() => jobId && getJob(jobId), `fj|${jobId}`);
  const rounds = useApiData(() => jobId && getRounds(jobId), `fr|${jobId}`);
  const j = job.data;
  const round = j?.round;
  const contributions = useApiData(() => jobId && round && getContributions(jobId, round), `fc|${jobId}|${round}`);
  const action = usePlannedAction();

  const preview = [jobs, options, job, rounds, contributions].some((r) => isPreview(r.data));
  const act = async (name) => { if (await action.run(() => controlJob(jobId, name), `Federated job ${name === 'stop' ? 'stopped' : name === 'pause' ? 'paused' : 'resumed'}.`)) job.reload(); };
  const points = (rounds.data || []).filter((r) => r.global_accuracy != null).map((r) => ({ x: r.round, y: r.global_accuracy, tip: `Round ${r.round}: ${r.global_accuracy.toFixed(2)}` }));

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1500 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        {(jobs.data?.length || 0) > 1 && <ToolbarSelect ariaLabel="Federated job" value={jobId} onChange={setPicked} options={jobs.data.map((x) => ({ id: x.id, label: x.name }))} />}
        {j && <StatusDot status={j.status} label={`${j.status.charAt(0).toUpperCase()}${j.status.slice(1)} · round ${j.round} of ${j.settings.rounds}`} />}
        {j && LIVE.has(j.status) && (
          <>
            <Button variant="outlined" size="small" disabled={action.busy} onClick={() => act(j.status === 'paused' ? 'resume' : 'pause')}>{j.status === 'paused' ? 'Resume' : 'Pause'}</Button>
            <Button variant="outlined" size="small" color="error" disabled={action.busy} onClick={() => act('stop')}>Stop</Button>
          </>
        )}
      </ToolbarActions>
      {(jobs.loading || job.loading) && <LinearProgress />}
      {jobs.error && <Alert severity="error">{jobs.error}</Alert>}
      {!jobs.loading && !jobId && <Alert severity="info">No federated jobs in this project.</Alert>}
      {j && (
        <>
          <Box>
            <ScreenHeader
              title={<Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 1 }}>Federated training · {j.name}{j.preview && <Chip size="small" color="secondary" variant="outlined" label="PREVIEW" sx={{ height: 18, fontSize: 10, fontWeight: 700 }} />}</Box>}
              subtitle={`${j.model_label} · ${j.sites.length} site${j.sites.length === 1 ? '' : 's'} · coordinator on ${j.coordinator}`}
            />
            <LinearProgress variant="determinate" value={(100 * j.round) / (j.settings.rounds || 1)} sx={{ mt: 1, height: 3 }} />
          </Box>
          <ActionNotice notice={action.notice} onClose={action.clear} />
          <Box sx={{ display: 'flex', gap: 2, alignItems: 'flex-start' }}>
            <Box sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 2 }}>
              {j.settings.secure_aggregation && (
                <Alert severity="info" icon={<Lock fontSize="small" />}>
                  Data stays at the sites: each site trains locally and sends only model updates, combined with secure aggregation.
                </Alert>
              )}
              <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: 'repeat(auto-fill, minmax(230px, 1fr))' }}>
                {j.sites.map((site) => {
                  const [status, label] = SITE_STATUS[site.status];
                  return (
                    <Paper key={site.id} variant="outlined" sx={{ p: 1.5, borderRadius: '10px', display: 'flex', flexDirection: 'column', gap: 0.75 }}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Apartment sx={{ fontSize: 16, color: 'primary.main' }} />
                        <Typography noWrap sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }}>{site.name}</Typography>
                        <StatusDot size="small" status={status} label={label} />
                      </Box>
                      {site.location && <Typography variant="caption" color="text.secondary">{site.location}</Typography>}
                      <KeyValueList rows={[
                        ['Local samples', site.local_samples.toLocaleString()],
                        site.last_round != null && ['Last round', `round ${site.last_round}${site.last_seen_at ? ` · ${formatTime(site.last_seen_at)}` : ''}`],
                        site.hardware && ['Hardware', site.hardware],
                      ]} />
                    </Paper>
                  );
                })}
              </Box>
              <Panel title="Global model accuracy by round" actions={<Typography variant="caption" color="text.secondary">weighted over the sites’ held-out splits</Typography>}>
                <XYChart height={170} series={[{ id: 'acc', label: 'Global accuracy', dots: true, points }]}
                         xDomain={[1, j.settings.rounds]} xTicks={[{ value: 1, label: 'round 1' }, { value: j.settings.rounds, label: `round ${j.settings.rounds}` }]}
                         ariaLabel="Global model accuracy by round" />
              </Panel>
              <Panel title={`Contribution by site, round ${j.round}`} bodySx={{ px: 0 }}>
                <ComparisonTable
                  ariaLabel="Contribution by site"
                  labelHeader="Site"
                  columns={[{ key: 'n', label: 'Samples used' }, { key: 'w', label: 'Weight' }, { key: 'loss', label: 'Local loss' }, { key: 'norm', label: 'Update norm' }, { key: 's', label: 'Status' }]}
                  rows={(contributions.data || []).map((c) => {
                    const [status, label] = CONTRIBUTION[c.status];
                    return {
                      key: c.site_id, label: c.site_name,
                      values: {
                        n: c.samples_used.toLocaleString(), w: c.weight.toFixed(2), loss: c.local_loss.toFixed(2), norm: c.update_norm.toFixed(2),
                        s: <StatusDot size="small" status={status} label={c.late_by_seconds ? `${label} by ${Math.round(c.late_by_seconds / 60)} m` : label} />,
                      },
                    };
                  })}
                />
              </Panel>
            </Box>
            {options.data && <SettingsPanel key={jobId} job={j} options={options.data} busy={action.busy} onSave={async (s) => { if (await action.run(() => saveSettings(jobId, s), 'Settings saved; they apply from the next round.')) job.reload(); }} />}
          </Box>
        </>
      )}
    </Box>
  );
}
