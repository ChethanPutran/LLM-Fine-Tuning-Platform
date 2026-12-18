// The Logs screen's left column: the run picker and the run's steps with their state and line counts.
import { Box, ButtonBase, MenuItem, TextField, Typography } from '@mui/material';
import { statusLabel, statusTone, TONE_COLOR } from '../../../components/ui/status';
import { formatDuration, formatTime } from '../../../utils/format';
import { secondsBetween } from '../time';

const MARK = { success: '✓', info: '●', warning: '■', error: '!', neutral: '○' };


const stepState = (step) => {
  const parts = [statusLabel(step.status)];
  if (step.status === 'running' && step.message) parts.push(step.message);
  else if (step.started_at) parts.push(formatDuration(secondsBetween(step.started_at, step.ended_at)));
  return parts.filter(Boolean).join(' · ');
};

const compact = (n) => (n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n));

function Row({ active, mark, tone, title, sub, count, onClick }) {
  return (
    <ButtonBase
      onClick={onClick}
      aria-current={active ? 'true' : undefined}
      sx={{
        display: 'flex', alignItems: 'center', gap: 1, px: 1.25, py: 0.85, borderRadius: '7px', width: '100%',
        textAlign: 'left', bgcolor: active ? 'primary.main' : 'transparent', color: active ? 'primary.contrastText' : 'text.primary',
        '&:hover': { bgcolor: active ? 'primary.main' : 'action.hover' },
      }}
    >
      <Box component="span" aria-hidden sx={{ width: 16, textAlign: 'center', fontWeight: 700, fontSize: 12, color: active ? 'inherit' : TONE_COLOR[tone] }}>
        {mark}
      </Box>
      <Box sx={{ flexGrow: 1, minWidth: 0 }}>
        <Typography sx={{ fontSize: 12, fontWeight: 600 }} noWrap>{title}</Typography>
        <Typography sx={{ fontSize: 11, opacity: active ? 0.9 : 1, color: active ? 'inherit' : 'text.secondary' }} noWrap>{sub}</Typography>
      </Box>
      {count != null && <Typography sx={{ fontSize: 11, color: active ? 'inherit' : 'text.secondary' }}>{compact(count)}</Typography>}
    </ButtonBase>
  );
}

export default function LogStepList({ runs, run, onPickRun, nodeId, onPickStep, counts }) {
  const total = Object.values(counts).reduce((sum, c) => sum + c.lines, 0);
  return (
    <Box sx={{ width: 240, flexShrink: 0, borderRight: 1, borderColor: 'divider', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
      <Box sx={{ p: 1.25, borderBottom: 1, borderColor: 'divider' }}>
        <TextField
          select size="small" fullWidth label="Run" value={run?.execution_id || ''}
          onChange={(e) => onPickRun(e.target.value)} disabled={!runs.length}
          slotProps={{ select: { renderValue: () => run?.pipeline_name || '' } }}
        >
          {runs.map((r) => (
            <MenuItem key={r.execution_id} value={r.execution_id} sx={{ display: 'block' }}>
              <Typography sx={{ fontSize: 13 }} noWrap>{r.pipeline_name}</Typography>
              <Typography variant="caption" color="text.secondary">{statusLabel(r.status)} · {formatTime(r.started_at)}</Typography>
            </MenuItem>
          ))}
        </TextField>
        {run && (
          <Typography variant="caption" color="text.secondary" component="div" sx={{ mt: 0.5 }} noWrap>
            {statusLabel(run.status)} · {formatDuration(secondsBetween(run.started_at, run.ended_at))}
          </Typography>
        )}
      </Box>
      <Box sx={{ p: 1, display: 'flex', flexDirection: 'column', gap: '2px', overflowY: 'auto' }}>
        {run && (
          <Row active={!nodeId} mark="≡" tone="neutral" title="All steps" sub="every line of the run" count={total} onClick={() => onPickStep(null)} />
        )}
        {(run?.steps || []).map((step) => {
          const tone = statusTone(step.status);
          return (
            <Row
              key={step.node_id}
              active={nodeId === step.node_id}
              mark={MARK[tone]}
              tone={tone}
              title={step.name}
              sub={stepState(step)}
              count={counts[step.node_id]?.lines}
              onClick={() => onPickStep(step.node_id)}
            />
          );
        })}
      </Box>
    </Box>
  );
}
