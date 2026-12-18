// When each step of a run ran, as bars on the run's time span (the proposed Runs screen's step timeline).
import { Box, Tooltip, Typography } from '@mui/material';
import { StatusDot, TONE_COLOR, statusTone } from '../../../components/ui';
import { formatDuration, formatTime, timelineBars } from '../../../utils/format';

const COLUMNS = '180px 1fr 80px';

export default function StepTimeline({ steps, now }) {
  const bars = timelineBars(steps, now);
  if (!bars.some((b) => b.left !== null)) return null;
  return (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: 1.5, overflow: 'hidden', mb: 1.5 }}>
      <Box sx={{ display: 'grid', gridTemplateColumns: COLUMNS, gap: 1.5, px: 1.5, py: 0.75, bgcolor: 'action.hover' }}>
        {['Step', 'Timeline', 'Time'].map((h, i) => (
          <Typography key={h} variant="caption" fontWeight={600} color="text.secondary" textAlign={i === 2 ? 'right' : 'left'}>
            {h}
          </Typography>
        ))}
      </Box>
      {bars.map(({ step, left, width, seconds }) => {
        const status = step.status === 'running' && step.control === 'paused' ? 'paused' : step.status;
        return (
          <Box key={step.node_id}
               sx={{ display: 'grid', gridTemplateColumns: COLUMNS, gap: 1.5, alignItems: 'center', px: 1.5, py: 0.75,
                 borderTop: 1, borderColor: 'divider' }}>
            <StatusDot status={status} label={step.name} sx={{ minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis' }} />
            <Box sx={{ position: 'relative', height: 10, borderRadius: 5, bgcolor: 'action.hover' }}>
              {left !== null && (
                <Tooltip title={`${formatTime(step.started_at)} → ${step.ended_at ? formatTime(step.ended_at) : 'now'}`}>
                  <Box sx={{ position: 'absolute', top: 0, height: 10, borderRadius: 5, left: `${left}%`, width: `${width}%`,
                    bgcolor: TONE_COLOR[statusTone(status)] }} />
                </Tooltip>
              )}
            </Box>
            <Typography variant="caption" color="text.secondary" textAlign="right">
              {seconds === null ? '—' : formatDuration(seconds)}
            </Typography>
          </Box>
        );
      })}
    </Box>
  );
}
