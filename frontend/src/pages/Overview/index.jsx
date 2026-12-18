// Project overview: the project's figures, recent runs and the next things to do (redesign screen 12).
import { Alert, Box, Button, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import {
  AccountTree as CanvasIcon, AutoAwesome as WizardIcon, CloudUpload as UploadIcon, Hub as StudioIcon,
} from '@mui/icons-material';
import { Link as RouterLink } from 'react-router-dom';
import { Panel, StatTile, StatusDot, ToolbarActions } from '../../components/ui';
import { useStatistics } from '../../hooks/useStatistics';
import { usePipelineRuns } from '../../hooks/usePipelineRuns';
import { formatTime, runProgress } from '../../utils/format';

const RECENT = 8;

export default function Overview() {
  const { statistics } = useStatistics();
  const { runs, liveCount, error } = usePipelineRuns();
  const finished = runs.filter((r) => r.status === 'completed').length;
  const failed = runs.filter((r) => r.status === 'failed').length;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1280 }}>
      <ToolbarActions>
        <Button variant="contained" component={RouterLink} to="/dashboard?tab=builder">Open Pipeline Canvas</Button>
      </ToolbarActions>

      {!error && runs.length === 0 && (
        <Alert severity="info" action={<Button size="small" component={RouterLink} to="/welcome">Get started</Button>}>
          This project is empty. The welcome page walks you through the first steps and offers sample projects.
        </Alert>
      )}

      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))' }}>
        <StatTile label="Pipeline runs" value={runs.length} hint={`${finished} completed · ${failed} failed`} />
        <StatTile label="Running now" value={liveCount} hint={liveCount ? 'see Runs for progress' : 'nothing running'} />
        <StatTile label="Jobs" value={statistics.totalJobs} hint={`${statistics.completedJobs} completed`} />
        <StatTile label="Jobs failed" value={statistics.failedJobs} hint={`${statistics.runningJobs} running`} />
      </Box>

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 2fr) minmax(0, 1fr)' } }}>
        <Panel
          title="Recent runs"
          actions={<Button size="small" component={RouterLink} to="/dashboard?tab=runs">All runs</Button>}
          bodySx={{ px: 0, pb: 0.5 }}
        >
          {error && <Typography sx={{ px: 2, pb: 1 }} color="error.main" variant="body2">{error}</Typography>}
          {!error && runs.length === 0 ? (
            <Typography sx={{ px: 2, pb: 1.5 }} color="text.secondary" variant="body2">
              No runs yet. Build a pipeline on the canvas and run it.
            </Typography>
          ) : (
            <Table size="small" aria-label="Recent runs">
              <TableHead>
                <TableRow>
                  <TableCell>Pipeline</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Steps</TableCell>
                  <TableCell>Started</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {runs.slice(0, RECENT).map((r) => {
                  const { done, total } = runProgress(r);
                  return (
                    <TableRow key={r.execution_id} hover>
                      <TableCell sx={{ maxWidth: 280, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {r.pipeline_name || 'Pipeline'}
                      </TableCell>
                      <TableCell><StatusDot status={r.status} /></TableCell>
                      <TableCell align="right">{done} / {total}</TableCell>
                      <TableCell>{formatTime(r.started_at)}</TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          )}
        </Panel>

        <Panel title="Next steps">
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
            <Button variant="outlined" startIcon={<UploadIcon />} component={RouterLink} to="/datasets" sx={{ justifyContent: 'flex-start' }}>
              Add a dataset
            </Button>
            <Button variant="outlined" startIcon={<CanvasIcon />} component={RouterLink} to="/dashboard?tab=builder" sx={{ justifyContent: 'flex-start' }}>
              Build a pipeline
            </Button>
            <Button variant="outlined" startIcon={<StudioIcon />} component={RouterLink} to="/studio/models" sx={{ justifyContent: 'flex-start' }}>
              Design a model
            </Button>
            <Button variant="outlined" startIcon={<WizardIcon />} component={RouterLink} to="/new" sx={{ justifyContent: 'flex-start' }}>
              New model wizard
            </Button>
          </Box>
        </Panel>
      </Box>
    </Box>
  );
}
