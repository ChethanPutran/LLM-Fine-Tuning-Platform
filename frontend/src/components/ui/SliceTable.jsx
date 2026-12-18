// Metrics by slice (evaluation report, model card): samples, each metric, the difference to the whole test set
// and, when a target is set, whether the slice meets it. Metric labels come from `labels` (key -> label).
import { Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import StatusDot from './StatusDot';
import { stateTone } from './stateTone';
import { statusLabel } from './status';
import { deltaColor, formatDelta, formatMetric, keyLabel } from '../../utils/metricFormat';

export default function SliceTable({ slices = [], labels = {}, metrics, showDelta = true }) {
  if (!slices.length) {
    return <Typography variant="body2" color="text.secondary">No slices: the dataset has no metadata to slice by.</Typography>;
  }
  const keys = metrics || Object.keys(slices[0].metrics || {});
  const deltaKey = keys[0];
  const hasStatus = slices.some((s) => s.status);
  return (
    <Table size="small" aria-label="Metrics by slice">
      <TableHead>
        <TableRow>
          <TableCell>Slice</TableCell>
          <TableCell align="right">Samples</TableCell>
          {keys.map((k) => <TableCell key={k} align="right">{labels[k] || keyLabel(k)}</TableCell>)}
          {showDelta && <TableCell align="right">vs overall</TableCell>}
          {hasStatus && <TableCell>Status</TableCell>}
        </TableRow>
      </TableHead>
      <TableBody>
        {slices.map((s) => {
          const delta = s.delta_vs_overall?.[deltaKey];
          return (
            <TableRow key={s.name}>
              <TableCell>{s.name}</TableCell>
              <TableCell align="right">{s.samples.toLocaleString()}</TableCell>
              {keys.map((k) => <TableCell key={k} align="right">{formatMetric(s.metrics?.[k])}</TableCell>)}
              {showDelta && <TableCell align="right" sx={{ color: deltaColor(delta) }}>{formatDelta(delta)}</TableCell>}
              {hasStatus && (
                <TableCell>{s.status && <StatusDot tone={stateTone(s.status)} label={statusLabel(s.status)} size="small" />}</TableCell>
              )}
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
