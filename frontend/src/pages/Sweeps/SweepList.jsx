// The project's sweeps; opening one shows its trials.
import { Alert, Box, LinearProgress, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, StatusDot, ToolbarActions } from '../../components/ui';
import useApiData from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { formatTime } from '../../utils/format';
import { listSweeps } from './api';
import { STRATEGY, objectiveText } from './format';

export default function SweepList() {
  const navigate = useNavigate();
  const sweeps = useApiData(listSweeps);
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1280 }}>
      <ToolbarActions><PreviewBadge show={isPreview(sweeps.data)} /></ToolbarActions>
      {sweeps.loading && <LinearProgress />}
      {sweeps.error && <Alert severity="error">{sweeps.error}</Alert>}
      <Panel title="Sweeps" bodySx={{ px: 0, pb: 0.5 }}>
        {sweeps.data?.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1.5 }}>No sweeps yet.</Typography>
        ) : (
          <Table size="small" aria-label="Sweeps">
            <TableHead>
              <TableRow>
                <TableCell>Sweep</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Strategy</TableCell>
                <TableCell align="right">Trials</TableCell>
                <TableCell align="right">Best</TableCell>
                <TableCell>Created</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(sweeps.data || []).map((s) => (
                <TableRow key={s.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/sweeps/${encodeURIComponent(s.id)}`)}>
                  <TableCell sx={{ fontWeight: 600 }}>{s.name}</TableCell>
                  <TableCell><StatusDot status={s.status} /></TableCell>
                  <TableCell>{STRATEGY[s.strategy] || s.strategy}</TableCell>
                  <TableCell align="right">{s.trials_completed + s.trials_pruned + s.trials_failed} / {s.max_trials}</TableCell>
                  <TableCell align="right">{s.best ? `${objectiveText(s.best.value)} ${s.objective.label}` : '—'}</TableCell>
                  <TableCell>{formatTime(s.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Panel>
    </Box>
  );
}
