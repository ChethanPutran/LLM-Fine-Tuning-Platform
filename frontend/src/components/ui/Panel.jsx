// A titled, outlined section of a screen, with optional actions on the right of its title.
import { Box, Paper, Typography } from '@mui/material';

export default function Panel({ title, actions, children, sx, bodySx }) {
  return (
    <Paper variant="outlined" sx={{ borderRadius: '10px', overflow: 'hidden', ...sx }}>
      {(title || actions) && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, pt: 1.5, pb: 1 }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }}>{title}</Typography>
          {actions}
        </Box>
      )}
      <Box sx={{ px: 2, pb: 1.5, ...bodySx }}>{children}</Box>
    </Paper>
  );
}
