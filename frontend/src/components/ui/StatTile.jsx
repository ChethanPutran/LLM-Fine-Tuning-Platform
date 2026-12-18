// A figure with its label and an optional hint line: the redesign's summary tile. `hintColor` colours the hint (a
// status line such as "✓ 58%"); `dense` is the admin designs' .tile padding (10 px 12 px). `valueSx` adjusts the figure
// (size, colour); `onClick` makes the tile open something (e.g. monitoring).
import { Paper, Typography } from '@mui/material';

export default function StatTile({ label, value, hint, hintColor, dense = false, sx, valueSx, onClick }) {
  return (
    <Paper variant="outlined" onClick={onClick} sx={{ p: dense ? '10px 12px' : 1.5, display: 'flex', flexDirection: 'column', gap: dense ? '2px' : 0.25, minWidth: 0, ...sx }}>
      <Typography variant="caption">{label}</Typography>
      <Typography sx={{ fontSize: 20, fontWeight: 700, lineHeight: 1.3, ...valueSx }}>{value}</Typography>
      {hint && <Typography variant="caption" sx={hintColor ? { color: hintColor } : undefined} noWrap>{hint}</Typography>}
    </Paper>
  );
}
