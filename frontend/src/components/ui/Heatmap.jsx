// A grid of cells shaded by value (0..1) in the accent colour, with a high/low legend and a tooltip per cell.
// `values`: rows of numbers; `cellTitle(r, c, v)` gives the tooltip text.
import { Box, Typography } from '@mui/material';

const STEPS = 6;
const shade = (v) => (theme) => `color-mix(in srgb, ${theme.palette.primary.main} ${Math.round(6 + Math.min(1, Math.max(0, v)) * 94)}%, ${theme.palette.background.paper})`;

export default function Heatmap({ values = [], cell = 14, cellTitle = (r, c, v) => `(${r}, ${c}): ${v.toFixed(2)}` }) {
  const cols = values[0]?.length || 0;
  return (
    <Box sx={{ display: 'flex', gap: 1.25, alignItems: 'flex-start' }}>
      <Box sx={{ display: 'grid', gridTemplateColumns: `repeat(${cols}, ${cell}px)`, gap: '1px' }}>
        {values.flatMap((row, r) =>
          row.map((v, c) => <Box key={`${r}-${c}`} title={cellTitle(r, c, v)} sx={{ width: cell, height: cell, borderRadius: '2px', bgcolor: shade(v) }} />),
        )}
      </Box>
      {cols > 0 && (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: '3px', alignItems: 'center' }}>
          <Typography sx={{ fontSize: 10, color: 'text.secondary' }}>high</Typography>
          {Array.from({ length: STEPS }, (_, i) => (
            <Box key={i} sx={{ width: cell, height: cell, borderRadius: '2px', bgcolor: shade(1 - i / (STEPS - 1)) }} />
          ))}
          <Typography sx={{ fontSize: 10, color: 'text.secondary' }}>low</Typography>
        </Box>
      )}
    </Box>
  );
}
