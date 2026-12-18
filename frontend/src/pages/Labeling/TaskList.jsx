// The project's labeling tasks; opening one goes to its labeling workspace.
import { Alert, Box, LinearProgress, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import MeterRow from '../../components/ui/MeterRow';
import useApiData from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { formatTime } from '../../utils/format';
import { listTasks } from './api';

export default function TaskList() {
  const navigate = useNavigate();
  const tasks = useApiData(listTasks);
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1280 }}>
      <ToolbarActions><PreviewBadge show={isPreview(tasks.data)} /></ToolbarActions>
      {tasks.loading && <LinearProgress />}
      {tasks.error && <Alert severity="error">{tasks.error}</Alert>}
      <Panel title="Labeling tasks" bodySx={{ px: 0, pb: 0.5 }}>
        {tasks.data?.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1.5 }}>No labeling tasks in this project.</Typography>
        ) : (
          <Table size="small" aria-label="Labeling tasks">
            <TableHead>
              <TableRow>
                <TableCell>Task</TableCell>
                <TableCell>Dataset</TableCell>
                <TableCell sx={{ width: 220 }}>Progress</TableCell>
                <TableCell>Labelers</TableCell>
                <TableCell align="right">Agreement</TableCell>
                <TableCell align="right">Disagreements</TableCell>
                <TableCell>Created</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(tasks.data || []).map((t) => (
                <TableRow key={t.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/labeling/${encodeURIComponent(t.id)}`)}>
                  <TableCell><Typography sx={{ fontSize: 13, fontWeight: 600 }}>{t.name}</Typography><Typography variant="caption" color="text.secondary">{t.task_label}</Typography></TableCell>
                  <TableCell>{t.dataset_id} · {t.dataset_version}</TableCell>
                  <TableCell><MeterRow label={null} value={t.labelled / (t.total || 1)} text={`${t.labelled.toLocaleString()} / ${t.total.toLocaleString()}`} /></TableCell>
                  <TableCell>{t.labelers.map((l) => l.name).join(', ')}</TableCell>
                  <TableCell align="right">{t.agreement ? t.agreement.value.toFixed(2) : '—'}</TableCell>
                  <TableCell align="right">{t.disagreements}</TableCell>
                  <TableCell>{formatTime(t.created_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Panel>
    </Box>
  );
}
