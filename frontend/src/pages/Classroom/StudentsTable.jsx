// Students' progress on an assignment: status, GPU quota used, the metric and the validator's error count.
import { Box, Table, TableBody, TableCell, TableHead, TableRow } from '@mui/material';
import { StatusDot, statusLabel } from '../../components/ui';
import InitialsAvatar from '../../components/ui/InitialsAvatar';
import UsageMeter from '../../components/ui/UsageMeter';

// Presentation only: the tone of a student's status.
const TONE = { submitted: 'completed', in_progress: 'running', not_started: 'paused' };

export default function StudentsTable({ students, metricLabel }) {
  return (
    <Table size="small" aria-label="Students">
      <TableHead>
        <TableRow>
          <TableCell>Student</TableCell>
          <TableCell>Status</TableCell>
          <TableCell sx={{ width: '26%' }}>GPU quota used</TableCell>
          <TableCell align="right">{metricLabel}</TableCell>
          <TableCell align="right">Validation errors</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {students.length === 0 && (
          <TableRow><TableCell colSpan={5} sx={{ color: 'text.secondary' }}>No student has started yet.</TableCell></TableRow>
        )}
        {students.map((s) => (
          <TableRow key={s.user_id} hover>
            <TableCell>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <InitialsAvatar name={s.name} id={s.user_id} size={22} />{s.name}
              </Box>
            </TableCell>
            <TableCell><StatusDot status={TONE[s.status] || s.status} label={statusLabel(s.status)} /></TableCell>
            <TableCell>
              <UsageMeter
                percent={s.gpu_quota_hours ? (100 * s.gpu_hours_used) / s.gpu_quota_hours : null}
                label={`${s.gpu_hours_used.toFixed(1)} / ${s.gpu_quota_hours} h`} labelWidth={56}
              />
            </TableCell>
            <TableCell align="right">{s.metric_value ?? '—'}</TableCell>
            <TableCell align="right" sx={{ color: s.validation_errors ? 'error.main' : 'text.primary' }}>
              {s.validation_errors ?? '—'}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
