// A run's steps in a row, joined by lines: a status mark, the step name and a short line under it.
// steps: [{ key, name, sub, status }] (status as in status.js).
import { Box, Typography } from '@mui/material';
import { TONE_COLOR, statusTone } from './status';

const MARK = { success: '✓', error: '!', info: '●', warning: '■', neutral: '–' };

export default function StepStrip({ steps }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', fontSize: 12 }} role="list" aria-label="Steps">
      {steps.map((s, i) => {
        const tone = statusTone(s.status);
        return (
          <Box key={s.key} role="listitem" sx={{ display: 'flex', alignItems: 'center', gap: 0.75, flex: '1 1 0', minWidth: 0 }}>
            <Box component="span" aria-hidden sx={{ width: 20, height: 20, flex: '0 0 20px', borderRadius: '50%', bgcolor: TONE_COLOR[tone], color: '#FFFFFF', fontSize: 11, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              {MARK[tone]}
            </Box>
            <Box sx={{ minWidth: 0 }}>
              <Typography noWrap sx={{ fontSize: 12, fontWeight: 600, color: tone === 'error' ? 'error.main' : 'text.primary' }}>{s.name}</Typography>
              {s.sub && <Typography noWrap variant="caption" color="text.secondary" component="div">{s.sub}</Typography>}
            </Box>
            {i < steps.length - 1 && <Box sx={{ flexGrow: 1, height: 2, mx: 1, minWidth: 12, bgcolor: tone === 'success' ? 'success.main' : 'divider' }} />}
          </Box>
        );
      })}
    </Box>
  );
}
