// The list column of a list-and-detail screen (models, deployments, batch jobs): a title with actions, then one
// row per item with a primary line and a secondary line (often a status). Selection is the caller's.
import { Box, List, ListItemButton, Paper, Typography } from '@mui/material';

export default function MasterList({ title, actions, items, selectedId, onSelect, empty, footer, loading, sx }) {
  return (
    <Paper variant="outlined" sx={{ borderRadius: '10px', overflow: 'hidden', alignSelf: 'start', ...sx }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.75, height: 44, borderBottom: 1, borderColor: 'divider' }}>
        <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }}>{title}</Typography>
        {actions}
      </Box>
      <List dense disablePadding sx={{ p: 1 }} aria-label={title}>
        {!loading && items.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ px: 1, py: 2 }}>{empty}</Typography>
        )}
        {items.map((item) => (
          <ListItemButton
            key={item.id}
            selected={item.id === selectedId}
            onClick={() => onSelect(item.id)}
            sx={{
              flexDirection: 'column', alignItems: 'flex-start', gap: '2px', borderRadius: '7px', py: 1, px: 1.5, mb: '2px',
              '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' },
              '&.Mui-selected .MuiTypography-root, &.Mui-selected [role=status]': { color: 'inherit' },
            }}
          >
            <Typography sx={{ fontSize: 12, fontWeight: 600 }} noWrap>{item.primary}</Typography>
            {item.secondary && (
              <Typography component="div" sx={{ fontSize: 12, color: 'text.secondary' }} noWrap>{item.secondary}</Typography>
            )}
          </ListItemButton>
        ))}
      </List>
      {footer && (
        <Typography component="div" variant="caption" sx={{ display: 'block', px: 1.75, pb: 1.5 }}>{footer}</Typography>
      )}
    </Paper>
  );
}
