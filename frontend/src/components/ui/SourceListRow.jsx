// One row of a macOS-style source list: the app sidebar and the Settings section list.
import { ListItemButton, ListItemIcon, ListItemText, Typography } from '@mui/material';

export default function SourceListRow({ icon, label, active, onClick, current = 'page', count }) {
  const Icon = icon;
  return (
    <ListItemButton
      selected={active}
      onClick={onClick}
      aria-current={active ? current : undefined}
      sx={{
        height: 30,
        px: 1.25,
        mb: '1px',
        '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' },
      }}
    >
      <ListItemIcon sx={{ minWidth: 26, color: active ? 'inherit' : 'primary.main' }}>
        <Icon sx={{ fontSize: 16 }} />
      </ListItemIcon>
      <ListItemText primary={label} slotProps={{ primary: { fontSize: 13, noWrap: true } }} />
      {count != null && (
        <Typography
          component="span"
          sx={{ fontSize: 11, color: active ? 'inherit' : 'text.secondary', opacity: active ? 0.85 : 1, ml: 1 }}
        >
          {count}
        </Typography>
      )}
    </ListItemButton>
  );
}
