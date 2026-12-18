// The list of a list-and-detail screen (models, deployments, batch jobs), shown in the window's list pane: a title
// with actions, then one row per item with a primary line and a secondary line (often a status). Selection is the
// caller's.
import { List, ListItemButton, Typography } from '@mui/material';
import ListPane from './ListPane';

export default function MasterList({ title, actions, items, selectedId, onSelect, empty, footer, loading }) {
  return (
    <ListPane title={title} actions={actions} footer={footer && <Typography component="div" variant="caption">{footer}</Typography>}>
      <List dense disablePadding aria-label={title}>
        {!loading && items.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ px: 1, py: 2 }}>{empty}</Typography>
        )}
        {items.map((item) => (
          <ListItemButton
            key={item.id}
            selected={item.id === selectedId}
            onClick={() => onSelect(item.id)}
            sx={{
              flexDirection: 'column', alignItems: 'flex-start', gap: '2px', borderRadius: '7px', py: '9px', px: 1.5, mb: '2px',
              '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' },
              '&.Mui-selected .MuiTypography-root, &.Mui-selected [role=status]': { color: 'inherit' },
            }}
          >
            <Typography sx={{ fontSize: 12, fontWeight: 600, lineHeight: 'normal' }} noWrap>{item.primary}</Typography>
            {item.secondary && (
              <Typography component="div" sx={{ fontSize: 12, lineHeight: 'normal', color: 'text.secondary' }} noWrap>{item.secondary}</Typography>
            )}
          </ListItemButton>
        ))}
      </List>
    </ListPane>
  );
}
