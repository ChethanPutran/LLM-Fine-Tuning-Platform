// One row of a macOS-style form: a right-aligned label and its control. Use inside a two-column grid
// (e.g. gridTemplateColumns: '110px minmax(0, 1fr)'). `top` aligns the label with the top of a tall control.
import { Box, Typography } from '@mui/material';

export default function FormRow({ label, htmlFor, top = false, children }) {
  return (
    <>
      <Typography
        component={htmlFor ? 'label' : 'span'}
        htmlFor={htmlFor}
        sx={{ fontSize: 13, textAlign: 'right', alignSelf: top ? 'start' : 'center', pt: top ? 0.75 : 0 }}
      >
        {label}
      </Typography>
      <Box sx={{ minWidth: 0 }}>{children}</Box>
    </>
  );
}
