// The heading of a detail screen: its title and a line of context under it (the window toolbar keeps the
// sidebar item's name). `children` go on the right, for small controls that belong to the heading.
import { Box, Typography } from '@mui/material';

export default function PageHeading({ title, subtitle, children }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, minWidth: 0 }}>
      <Box sx={{ display: 'flex', flexDirection: 'column', minWidth: 0, flexGrow: 1 }}>
        <Typography component="h2" sx={{ fontSize: 17, fontWeight: 700 }} noWrap>{title}</Typography>
        {subtitle && <Typography variant="caption" component="div" noWrap>{subtitle}</Typography>}
      </Box>
      {children}
    </Box>
  );
}
