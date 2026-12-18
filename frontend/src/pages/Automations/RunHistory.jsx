// An automation's firings (GET /automations/{id}/runs): when, what triggered it, the pipeline run and the outcome.
import { Link, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { Panel, StatusDot } from '../../components/ui';
import { formatDuration, formatTime } from '../../utils/format';

// AutomationRun.result as a run status for the dot's tone (presentation only).
const RESULT_TONE = { promoted: 'completed', succeeded: 'completed', kept_for_review: 'pending', skipped: 'skipped', failed: 'failed', running: 'running' };

export default function RunHistory({ runs, error }) {
  return (
    <Panel title="Run history" bodySx={{ px: 0, pb: 0.5 }}>
      {error && <Typography color="error.main" variant="body2" sx={{ px: 2, pb: 1 }}>{error}</Typography>}
      {!error && runs.length === 0 ? (
        <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1.5 }}>It has not run yet.</Typography>
      ) : (
        <Table size="small" aria-label="Run history">
          <TableHead>
            <TableRow>
              <TableCell>Started</TableCell>
              <TableCell>Trigger</TableCell>
              <TableCell>Run</TableCell>
              <TableCell>Result</TableCell>
              <TableCell align="right">Duration</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {runs.map((r) => (
              <TableRow key={r.id} hover>
                <TableCell sx={{ whiteSpace: 'nowrap' }}>{formatTime(r.started_at)}</TableCell>
                <TableCell>{r.trigger_summary}</TableCell>
                <TableCell>
                  {r.execution_id ? <Link component={RouterLink} to="/dashboard?tab=runs">#{r.run_number ?? r.execution_id.slice(0, 6)}</Link> : '—'}
                </TableCell>
                <TableCell><StatusDot status={RESULT_TONE[r.result] || r.result} label={r.result_text} /></TableCell>
                <TableCell align="right">{formatDuration(r.duration_seconds)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Panel>
  );
}
