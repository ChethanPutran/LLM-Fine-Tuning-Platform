// A list of checks, each with a status (good, review / warning, failed, ...), a title, how it was checked and a short
// result on the right: dataset quality checks, reproducibility checks.
import { Box, Typography } from '@mui/material';
import { TONE_COLOR } from './status';

const TONE = {
  good: 'success', review: 'warning', warning: 'warning', failed: 'error', error: 'error',
  computing: 'info', skipped: 'neutral',
};
const MARK = { success: '●', warning: '▲', error: '✕', info: '◌', neutral: '–' };

export default function CheckList({ items, onOpen }) {
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column' }}>
      {items.map((item) => {
        const tone = TONE[item.status] || 'neutral';
        return (
          <Box
            key={item.id}
            sx={{ display: 'flex', gap: 1.25, alignItems: 'flex-start', py: 0.75, borderBottom: 1, borderColor: 'divider', '&:last-of-type': { borderBottom: 0 } }}
          >
            <Box component="span" aria-hidden sx={{ color: TONE_COLOR[tone], width: 14, fontSize: 12, lineHeight: 1.6 }}>{MARK[tone]}</Box>
            <Box sx={{ flexGrow: 1, minWidth: 0 }}>
              <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{item.title}</Typography>
              {item.detail && <Typography variant="caption" color="text.secondary" component="div">{item.detail}</Typography>}
            </Box>
            <Typography sx={{ fontSize: 12, color: TONE_COLOR[tone], whiteSpace: 'nowrap' }}>{item.result}</Typography>
            {item.action && onOpen && (
              <Typography
                component="button"
                type="button"
                onClick={() => onOpen(item)}
                sx={{ fontSize: 12, color: 'primary.main', background: 'none', border: 0, cursor: 'pointer', p: 0 }}
              >
                {item.action}
              </Typography>
            )}
          </Box>
        );
      })}
    </Box>
  );
}
