// The designs' ".dot": a 7 px coloured circle before a label (inline, 5 px gap, raised 1 px). `color` is a theme path;
// on a selected list row (.Mui-selected) it turns white with the row's text.
import { Box } from '@mui/material';

export default function Dot({ color }) {
  return (
    <Box component="span" aria-hidden sx={{
      display: 'inline-block', width: 7, height: 7, borderRadius: '50%', mr: '5px', verticalAlign: '1px', bgcolor: color,
      '.Mui-selected &': { bgcolor: 'primary.contrastText' },
    }} />
  );
}
