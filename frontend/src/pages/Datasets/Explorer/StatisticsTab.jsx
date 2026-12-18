// Statistics of a dataset version: class balance, quality checks, histograms and the version history.
import { Alert, Box, Typography } from '@mui/material';
import { Panel } from '../../../components/ui';
import CheckList from '../../../components/ui/CheckList';
import DistributionBars from '../../../components/ui/DistributionBars';
import VersionStrip from './VersionStrip';
import { checkRows } from './quality';

const num = (v) => Number(v).toLocaleString();

export default function StatisticsTab({ stats, quality, versions, version, diff, unit }) {
  if (!stats) return null;
  if (stats.state === 'computing') return <Alert severity="info">The statistics of this version are being computed.</Alert>;
  if (stats.state === 'failed') return <Alert severity="error">{stats.error || 'The statistics could not be computed.'}</Alert>;
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.2fr) minmax(0, 1fr)' } }}>
        <Panel title="Class balance" actions={<Typography variant="caption" color="text.secondary">{unit} per class</Typography>}>
          {stats.classes.length ? (
            <DistributionBars
              labelled
              bars={stats.classes.map((c) => ({ key: c.name, label: c.name, value: c.count, tip: `${c.name}: ${num(c.count)} ${unit} (${(c.share * 100).toFixed(1)}%)` }))}
              ariaLabel={`${unit} per class: ${stats.classes.map((c) => `${c.name} ${num(c.count)}`).join(', ')}`}
            />
          ) : <Typography variant="body2" color="text.secondary">No labels: this data is unlabelled.</Typography>}
          <Typography variant="caption" color="text.secondary" component="div">
            {[stats.imbalance_ratio ? `Imbalance ratio ${stats.imbalance_ratio} : 1` : null, ...stats.warnings].filter(Boolean).join(' · ')}
          </Typography>
        </Panel>
        <Panel title="Quality checks">
          {quality?.length ? <CheckList items={checkRows(quality)} /> : <Typography variant="body2" color="text.secondary">No checks yet.</Typography>}
        </Panel>
      </Box>
      {stats.histograms.length > 0 && (
        <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: 'repeat(2, minmax(0, 1fr))' } }}>
          {stats.histograms.map((h) => {
            const first = h.bins[0];
            const last = h.bins[h.bins.length - 1];
            return (
              <Panel key={h.id} title={h.title} actions={<Typography variant="caption" color="text.secondary">{h.note}</Typography>}>
                <DistributionBars
                  height={130}
                  bars={h.bins.map((b) => ({ key: b.lo, value: b.count, tip: `${num(b.lo)}–${num(b.hi)}${h.unit ? ` ${h.unit}` : ''}: ${num(b.count)} ${unit}` }))}
                  range={first ? [num(first.lo), num(last.hi)] : null}
                  ariaLabel={`${h.title} histogram`}
                />
              </Panel>
            );
          })}
        </Box>
      )}
      {versions?.length > 0 && (
        <Panel title="Versions">
          <VersionStrip versions={versions} selected={version} diff={diff} unit={unit} />
        </Panel>
      )}
    </Box>
  );
}
