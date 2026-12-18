// A legend entry for a chart or bar: a small coloured mark and its label. `shape`: 'dot' or 'square'.
import { Box } from '@mui/material';

export default function LegendItem({ color, label, shape = 'dot' }) {
  return (
    <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5, fontSize: 11, color: 'text.secondary' }}>
      <Box component="span" aria-hidden sx={{ width: 8, height: 8, borderRadius: shape === 'dot' ? '50%' : '2px', bgcolor: color, flexShrink: 0 }} />
      {label}
    </Box>
  );
}
