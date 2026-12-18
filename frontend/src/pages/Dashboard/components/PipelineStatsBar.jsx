// Stage counts of the pipeline on the canvas, as shared stat tiles.
import { Box } from '@mui/material';
import { StatTile } from '../../../components/ui';

export const PipelineStatsBar = ({ pipeline }) => {
  if (!pipeline.length) return null;
  const count = (pred) => pipeline.filter(pred).length;
  const done = count((s) => s.status === 'completed');
  const running = count((s) => s.status === 'running');
  const failed = count((s) => s.status === 'failed');
  return (
    <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(160px, 1fr))', mb: 2 }}>
      <StatTile label="Stages" value={pipeline.length} />
      <StatTile label="Completed" value={done} />
      <StatTile label="Running" value={running} />
      <StatTile label="Pending" value={pipeline.length - done - running - failed} hint={failed ? `${failed} failed` : undefined} />
    </Box>
  );
};
