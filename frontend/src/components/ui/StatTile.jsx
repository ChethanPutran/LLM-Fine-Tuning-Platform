// A figure with its label and an optional hint line: the redesign's summary tile.
import { Paper, Typography } from '@mui/material';

export default function StatTile({ label, value, hint }) {
  return (
    <Paper variant="outlined" sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 0.25, minWidth: 0 }}>
      <Typography variant="caption">{label}</Typography>
      <Typography sx={{ fontSize: 20, fontWeight: 700, lineHeight: 1.3 }}>{value}</Typography>
      {hint && <Typography variant="caption" noWrap>{hint}</Typography>}
    </Paper>
  );
}
