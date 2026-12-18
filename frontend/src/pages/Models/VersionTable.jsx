// A registered model's versions: stage, the run that produced it, headline metrics, size and age.
import { Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import StatusDot from '../../components/ui/StatusDot';
import { stateTone } from '../../components/ui/stateTone';
import { statusLabel } from '../../components/ui/status';
import { formatBytes, formatTime } from '../../utils/format';
import { formatMetric, keyLabel } from '../../utils/metricFormat';

const fromText = (v) => {
  const run = v.source?.run_number ? `Run #${v.source.run_number}` : v.source?.step_name;
  const parts = [run, v.stage === 'training' ? 'in progress' : v.optimization].filter(Boolean);
  return parts.length ? parts.join(' · ') : '—';
};

export default function VersionTable({ versions, selected, onSelect }) {
  if (!versions.length) {
    return <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1 }}>No versions yet.</Typography>;
  }
  const metricKeys = [...new Set(versions.flatMap((v) => Object.keys(v.metrics || {})))];
  const provisional = versions.some((v) => v.metrics_provisional);
  return (
    <>
      <Table size="small" aria-label="Versions">
        <TableHead>
          <TableRow>
            <TableCell>Version</TableCell>
            <TableCell>Stage</TableCell>
            <TableCell>From</TableCell>
            {metricKeys.map((k) => <TableCell key={k} align="right">{keyLabel(k)}</TableCell>)}
            <TableCell align="right">Size</TableCell>
            <TableCell>Created</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {versions.map((v) => (
            <TableRow key={v.version} hover selected={v.version === selected} onClick={() => onSelect(v.version)}
                      sx={{ cursor: 'pointer' }}>
              <TableCell sx={{ fontWeight: 700 }}>
                v{v.version}
                {v.description && (
                  <Typography variant="caption" component="div" noWrap sx={{ fontWeight: 400, maxWidth: 220 }}>{v.description}</Typography>
                )}
              </TableCell>
              <TableCell>{v.stage ? <StatusDot tone={stateTone(v.stage)} label={statusLabel(v.stage)} /> : '—'}</TableCell>
              <TableCell>{fromText(v)}</TableCell>
              {metricKeys.map((k) => (
                <TableCell key={k} align="right">
                  {formatMetric(v.metrics?.[k])}{v.metrics_provisional && v.metrics?.[k] !== undefined ? '*' : ''}
                </TableCell>
              ))}
              <TableCell align="right">{formatBytes(v.size_bytes)}</TableCell>
              <TableCell sx={{ whiteSpace: 'nowrap' }}>{formatTime(v.created_at) || '—'}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {provisional && (
        <Typography variant="caption" sx={{ display: 'block', px: 2, pt: 1 }}>
          * validation metrics so far; final metrics come from the Evaluate step.
        </Typography>
      )}
    </>
  );
}
