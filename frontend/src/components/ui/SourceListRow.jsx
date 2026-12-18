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
        height: 27,
        px: 1.25,
        flex: '0 0 27px',
        '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' },
      }}
    >
      <ListItemIcon sx={{ minWidth: 23, color: active ? 'inherit' : 'primary.main' }}>
        {typeof icon === 'string' ? <DesignIcon name={icon} size={15} /> : <Icon sx={{ fontSize: 16 }} />}
      </ListItemIcon>
      <ListItemText primary={label} sx={{ my: 0 }} slotProps={{ primary: { fontSize: 13, lineHeight: 'normal', noWrap: true } }} />
      {count != null && (
        <Typography
          component="span"
          sx={{ fontSize: 11, lineHeight: 'normal', color: active ? 'inherit' : 'text.secondary', ml: 1 }}
        >
          {count}
        </Typography>
      )}
    </ListItemButton>
  );
}
