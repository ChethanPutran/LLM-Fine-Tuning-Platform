// One row of a macOS-style source list: the app sidebar and the Settings section list. `icon` is an icon component, or
// the name of a design icon (components/ui/designIcons), drawn as in the designs.
import { ListItemButton, ListItemIcon, ListItemText, Typography } from '@mui/material';
import DesignIcon from './DesignIcon';
import { DESIGN_ICONS } from './designIcons';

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
        mb: '2px',
        '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' },
      }}
    >
      <ListItemIcon sx={{ minWidth: 23, color: active ? 'inherit' : 'primary.main' }}>
        {typeof icon === 'string' ? <DesignIcon name={icon} size={15} /> : <Icon sx={{ fontSize: 16 }} />}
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
