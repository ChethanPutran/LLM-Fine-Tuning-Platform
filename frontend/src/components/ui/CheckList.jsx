// A list of checks, each with a status (good, review / warning, failed, ...), a title, how it was checked and a short
// result on the right: dataset quality checks, reproducibility checks.
import { Box, Typography } from '@mui/material';
import { TONE_COLOR } from './status';

const TONE = {
  good: 'success', review: 'warning', warning: 'warning', failed: 'error', error: 'error',
  computing: 'info', skipped: 'neutral',
};
const MARK = { success: '●', warning: '▲', error: '✕', info: '◌', neutral: '–' };

/** The designs' check rows (look="design"): 10 px apart, each over a light rule, 12 px text at 1.4 line height. */
function DesignList({ items, onOpen }) {
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
      {items.map((item) => {
        const tone = TONE[item.status] || 'neutral';
        return (
          <Box key={item.id} sx={{ display: 'flex', gap: '10px', alignItems: 'flex-start', fontSize: 12, lineHeight: 1.4, pb: '6px', borderBottom: 1, borderColor: 'gridline' }}>
            <Box component="span" aria-hidden sx={{ color: TONE_COLOR[tone], width: 14 }}>{MARK[tone]}</Box>
            <Box sx={{ display: 'flex', flexDirection: 'column', flexGrow: 1, minWidth: 0 }}>
              <Box component="span" sx={{ fontWeight: 600 }}>{item.title}</Box>
              {item.detail && <Box component="span" sx={{ fontSize: 11, color: 'text.secondary' }}>{item.detail}</Box>}
            </Box>
            <Box component="span" sx={{ color: TONE_COLOR[tone], whiteSpace: 'nowrap' }}>{item.result}</Box>
            {item.action && onOpen && (
              <Box component="button" type="button" onClick={() => onOpen(item)}
                   sx={{ font: 'inherit', fontSize: 12, color: 'primary.dark', background: 'none', border: 0, cursor: 'pointer', p: 0 }}>
                {item.action}
              </Box>
            )}
          </Box>
        );
      })}
    </Box>
  );
}

export default function CheckList({ items, onOpen, look }) {
  if (look === 'design') return <DesignList items={items} onOpen={onOpen} />;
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
