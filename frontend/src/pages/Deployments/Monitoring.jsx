// Monitoring of one deployment (d21 "Monitoring"): traffic tiles, latency, predicted classes against the training
// data, input drift, alerts and alert rules, over a time window.
import { useCallback, useState } from 'react';
import {
  Alert, Box, Button, Table, TableBody, TableCell, TableHead, TableRow, ToggleButton, ToggleButtonGroup, Typography,
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatTile, StatusDot, ToolbarActions } from '../../components/ui';
import PageHeading from '../../components/ui/PageHeading';
import LineChart from '../../components/ui/LineChart';
import BarChart from '../../components/ui/BarChart';
import ChartLegend from '../../components/ui/ChartLegend';
import { stateTone } from '../../components/ui/stateTone';
import { statusLabel } from '../../components/ui/status';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { formatTime } from '../../utils/format';
import { chartPoints, formatPercent, niceMax } from '../../utils/metricFormat';
import { getDeployment, getMonitoring, listAlerts } from './api';
import { deploymentLine, deploymentTitle } from './format';
import AlertRulesDialog from './AlertRulesDialog';

// The `window` values of GET .../metrics (its query parameter in the contract).
const WINDOWS = ['1h', '24h', '7d', '30d'];

export default function Monitoring() {
  const navigate = useNavigate();
  const { deploymentId } = useParams();
  const [span, setSpan] = useState('24h');
  const [rulesOpen, setRulesOpen] = useState(false);
  const depLoader = useCallback(() => getDeployment(deploymentId), [deploymentId]);
  const metricsLoader = useCallback(() => getMonitoring(deploymentId, span), [deploymentId, span]);
  const alertsLoader = useCallback(() => listAlerts(deploymentId), [deploymentId]);
  const dep = useApiData(depLoader);
  const metrics = useApiData(metricsLoader);
  const alerts = useApiData(alertsLoader);
  const m = metrics.data;
  const s = dep.data?.summary;
  const latencyMax = niceMax([...chartPoints(m?.latency_p50), ...chartPoints(m?.latency_p95)].map((p) => p.value));
  const classSeries = [
    { label: 'Training', color: 'text.disabled', values: (m?.classes || []).map((c) => c.reference), display: (m?.classes || []).map((c) => formatPercent(c.reference, 0)) },
    { label: `Last ${m?.window || span}`, color: 'primary.main', values: (m?.classes || []).map((c) => c.current), display: (m?.classes || []).map((c) => formatPercent(c.current, 0)) },
  ];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(dep.data) || isPreview(metrics.data) || isPreview(alerts.data)} />
        <ToggleButtonGroup size="small" exclusive value={span} onChange={(_, v) => v && setSpan(v)}
                           sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12 } }}>
          {WINDOWS.map((w) => <ToggleButton key={w} value={w}>{w.replace(/(\d+)/, '$1 ')}</ToggleButton>)}
        </ToggleButtonGroup>
        <Button size="small" variant="outlined" onClick={() => navigate(`/deployments/${encodeURIComponent(deploymentId)}`)}>Deployment</Button>
        <Button size="small" variant="outlined" onClick={() => setRulesOpen(true)}>Alert Rules…</Button>
      </ToolbarActions>

      <PageHeading
        title={s ? `Monitoring · ${deploymentTitle(s)}` : 'Monitoring'}
        subtitle={s ? `${deploymentLine({ ...s, started_at: null }, dep.data.target_label)} · ${s.replicas_desired} replicas` : ''}
      />
      {(dep.error || metrics.error) && <Alert severity="error">{dep.error || metrics.error}</Alert>}
      {m?.banner && <Alert severity="warning">{m.banner}</Alert>}

      {m && (
        <>
          <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))' }}>
            {m.tiles.map((t) => (
              <StatTile key={t.key} label={t.label} value={t.display}
                        hint={t.status
                          ? <StatusDot tone={stateTone(t.status)} label={[statusLabel(t.status), t.detail].filter(Boolean).join(', ')} size="small" />
                          : t.detail} />
            ))}
          </Box>

          <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1fr) minmax(0, 1fr)' } }}>
            <Panel title="Latency">
              <LineChart unit=" ms" ariaLabel={`Latency p50 and p95 over ${m.window}`} yMax={latencyMax}
                         series={[{ key: 'p50', label: 'p50', points: chartPoints(m.latency_p50) },
                           { key: 'p95', label: 'p95', points: chartPoints(m.latency_p95) }]} />
            </Panel>
            <Panel title="Predicted classes" actions={<ChartLegend series={classSeries} />}>
              {m.classes.length
                ? <BarChart categories={m.classes.map((c) => c.label)} series={classSeries}
                            ariaLabel="Share of predictions per class compared with the training data" />
                : <Typography variant="body2" color="text.secondary">Class shares apply to classifiers only.</Typography>}
            </Panel>
          </Box>

          <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.2fr) minmax(0, 1fr)' } }}>
            <Panel title="Input drift" bodySx={{ px: 0, pb: 1 }}>
              <Table size="small" aria-label="Input drift">
                <TableHead>
                  <TableRow>
                    <TableCell>Input</TableCell>
                    <TableCell>Measure</TableCell>
                    <TableCell align="right">Score</TableCell>
                    <TableCell>Status</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {m.drift.map((d) => (
                    <TableRow key={d.input}>
                      <TableCell>{d.input}</TableCell>
                      <TableCell sx={{ color: 'text.secondary' }}>{d.measure.toUpperCase()}</TableCell>
                      <TableCell align="right">{d.score}</TableCell>
                      <TableCell>
                        <StatusDot tone={stateTone(d.status)} label={`${statusLabel(d.status)}${d.since ? ` since ${formatTime(d.since)}` : ''}`} size="small" />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </Panel>
            <Panel title="Alerts">
              {(alerts.data?.items || []).length === 0 && <Typography variant="body2" color="text.secondary">No alerts.</Typography>}
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
                {(alerts.data?.items || []).map((a) => (
                  <Box key={a.alert_id} sx={{ display: 'flex', flexDirection: 'column' }}>
                    <StatusDot tone={a.status === 'open' ? stateTone(a.severity) : 'success'} label={a.message} />
                    <Typography variant="caption" sx={{ pl: 1.75 }}>
                      {formatTime(a.started_at)} · {a.status === 'open' ? 'open' : `resolved ${formatTime(a.resolved_at)}`}
                    </Typography>
                  </Box>
                ))}
              </Box>
            </Panel>
          </Box>
        </>
      )}
      <AlertRulesDialog deploymentId={deploymentId} open={rulesOpen} onClose={() => setRulesOpen(false)} />
    </Box>
  );
}
