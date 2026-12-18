// Horizontal bars with a label and a figure per row, and an optional dashed baseline (e.g. a starter result).
// `items` = [{ key, label, value, display, tip }]; bars run from `min` (default 0) to `max` (default the largest value).
import { Box, Tooltip, Typography } from '@mui/material';

const LABEL = 118;
const FIGURE = 44;
const GAP = 8;

export default function HorizontalBars({ items, min = 0, max, baseline, color = 'primary.main', ariaLabel, gap = 0.75 }) {
  const top = max ?? Math.max(...items.map((i) => i.value), min + 1);
  const frac = (v) => Math.max(0, Math.min(1, (v - min) / ((top - min) || 1)));
  const track = `(100% - ${LABEL + FIGURE + 2 * GAP}px)`;
  return (
    <Box role="img" aria-label={ariaLabel} sx={{ position: 'relative', display: 'flex', flexDirection: 'column', gap, pb: baseline ? 2.5 : 0 }}>
      {items.map((item) => (
        <Tooltip key={item.key} title={item.tip || ''} placement="top">
          <Box sx={{ display: 'flex', alignItems: 'center', gap: `${GAP}px`, fontSize: 12 }}>
            <Typography component="span" noWrap sx={{ width: LABEL, flexShrink: 0, fontSize: 12 }}>{item.label}</Typography>
            <Box sx={{ flexGrow: 1, height: 12 }}>
              <Box sx={{ width: `${frac(item.value) * 100}%`, minWidth: 2, height: 12, borderRadius: '0 4px 4px 0', bgcolor: color }} />
            </Box>
            <Typography component="span" sx={{ width: FIGURE, flexShrink: 0, textAlign: 'right', fontSize: 12, fontVariantNumeric: 'tabular-nums' }}>
              {item.display ?? item.value}
            </Typography>
          </Box>
        </Tooltip>
      ))}
      {baseline && (
        <Box
          aria-hidden
          sx={{
            position: 'absolute', top: 0, bottom: 0, left: `calc(${LABEL + GAP}px + ${track} * ${frac(baseline.value)})`,
            borderLeft: '1px dashed', borderColor: 'text.secondary',
          }}
        >
          <Typography component="span" sx={{ position: 'absolute', bottom: 0, transform: 'translateX(-50%)', fontSize: 10, color: 'text.secondary', whiteSpace: 'nowrap' }}>
            {baseline.label}
          </Typography>
        </Box>
      )}
    </Box>
  );
}
