// A compact source list of filters (categories, folders, ...) with a count on the right of each row.
// `items`: [{id, label, count}]; the selected row uses the accent colour.
import { Box, ListItemButton, Typography } from '@mui/material';

export default function CountedList({ items, value, onChange, sx }) {
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', ...sx }}>
      {items.map((it) => (
        <ListItemButton
          key={it.id}
          selected={value === it.id}
          onClick={() => onChange(it.id)}
          sx={{ height: 28, px: 1.25, borderRadius: '6px', mb: '1px', '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' } }}
        >
          <Typography noWrap sx={{ fontSize: 13, flex: 1 }}>{it.label}</Typography>
          {it.count != null && <Typography sx={{ fontSize: 11, opacity: 0.75 }}>{it.count}</Typography>}
        </ListItemButton>
      ))}
    </Box>
  );
}
