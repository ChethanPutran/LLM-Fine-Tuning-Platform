// Steps running or waiting in every project, with the memory each one reserves.
import { Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { StatusDot, compactTableSx, statusLabel } from '../../components/ui';

// Presentation only: the tone of a queue state.
const TONE = { running: 'running', waiting_for_memory: 'paused', queued: 'queued', paused: 'paused' };

export default function QueueTable({ queue }) {
  if (!queue.length) {
    return <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1.5 }}>Nothing is running or waiting.</Typography>;
  }
  return (
    <Table size="small" aria-label="Job queue" sx={compactTableSx}>
      <TableHead>
        <TableRow>
          <TableCell>Job</TableCell>
          <TableCell>Project</TableCell>
          <TableCell>State</TableCell>
          <TableCell>Machine</TableCell>
          <TableCell align="right">Reserved</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {queue.map((q) => (
          <TableRow key={q.job_id}>
            <TableCell>{q.label}</TableCell>
            <TableCell>{q.project_name}</TableCell>
            <TableCell><StatusDot status={TONE[q.state] || q.state} label={statusLabel(q.state)} sx={{ fontWeight: 400 }} /></TableCell>
            <TableCell>{q.machine_id || '—'}</TableCell>
            <TableCell align="right" sx={{ fontVariantNumeric: 'tabular-nums' }}>
              {`${Number(q.reserved_memory_gb).toLocaleString(undefined, { maximumFractionDigits: 1 })} GB`}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
