// A line icon drawn as in the proposed designs: a 24×24 path with a 1.8 px round stroke. `name` picks a path from
// designIcons/ (copied from the design files). `color` is a theme colour ('primary.main') or a CSS colour; by default
// the icon takes the text colour.
import { Box } from '@mui/material';
import { DESIGN_ICONS } from './designIcons';

export default function DesignIcon({ name, size = 15, color = 'inherit', strokeWidth = 1.8, sx }) {
  const d = DESIGN_ICONS[name];
  if (!d) return null;
  return (
    <Box
      component="svg"
      viewBox="0 0 24 24"
      aria-hidden="true"
      sx={{ width: size, height: size, flexShrink: 0, color, fill: 'none', stroke: 'currentColor', strokeWidth, strokeLinecap: 'round', strokeLinejoin: 'round', ...sx }}
    >
      <path d={d} />
    </Box>
  );
}
