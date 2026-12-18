// A registered model's versions: stage, the run that produced it, headline metrics, size and age.
import { Box, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import Pill from '../../components/ui/Pill';
import { stateTone } from '../../components/ui/stateTone';
import { statusLabel } from '../../components/ui/status';
import { formatBytes, formatDay } from '../../utils/format';
import { formatMetric, keyLabel } from '../../utils/metricFormat';

const fromText = (v) => {
  const run = v.source?.run_number ? `Run #${v.source.run_number}` : v.source?.step_name;
  const parts = [run, v.stage === 'training' ? 'in progress' : v.description].filter(Boolean);
  return parts.length ? parts.join(' · ') : '—';
};

export default function VersionTable({ versions, selected, onSelect, metricLabels = {} }) {
  if (!versions.length) {
    return <Typography variant="body2" color="text.secondary">No versions yet.</Typography>;
  }
  const metricKeys = [...new Set(versions.flatMap((v) => Object.keys(v.metrics || {})))];
  const provisional = versions.some((v) => v.metrics_provisional);
  return (
    <Box>
      <Box sx={{ border: 1, borderColor: 'divider', borderRadius: '10px', overflow: 'hidden' }}>
        <Table size="small" aria-label="Versions">
          <TableHead>
            <TableRow>
              <TableCell>Version</TableCell>
              <TableCell>Stage</TableCell>
              <TableCell>From</TableCell>
              {metricKeys.map((k) => <TableCell key={k}>{metricLabels[k] || keyLabel(k)}</TableCell>)}
              <TableCell>Size</TableCell>
              <TableCell>Created</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {versions.map((v, i) => (
              <TableRow key={v.version} hover selected={v.version === selected} onClick={() => onSelect(v.version)}
                        sx={{ cursor: 'pointer', '&:last-child td': i === versions.length - 1 ? { border: 0 } : {} }}>
                <TableCell sx={{ fontWeight: 700 }}>v{v.version}</TableCell>
                <TableCell>{v.stage ? <Pill tone={stateTone(v.stage)} label={statusLabel(v.stage)} /> : '—'}</TableCell>
                <TableCell>{fromText(v)}</TableCell>
                {metricKeys.map((k) => (
                  <TableCell key={k}>
                    {v.metrics?.[k] === undefined ? '—' : `${formatMetric(v.metrics[k])}${v.metrics_provisional ? '*' : ''}`}
                  </TableCell>
                ))}
                <TableCell>{formatBytes(v.size_bytes, 'MB')}</TableCell>
                <TableCell sx={{ whiteSpace: 'nowrap', color: 'text.secondary' }}>{formatDay(v.created_at) || '—'}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </Box>
      {provisional && (
        <Typography variant="caption" sx={{ display: 'block', mt: 1 }}>
          * validation accuracy so far; final metrics come from the Evaluate step.
        </Typography>
      )}
    </Box>
  );
}
