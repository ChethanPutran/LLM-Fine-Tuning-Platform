// A status as a coloured dot and a label (never colour alone), the redesign's one status indicator.
import { Box } from '@mui/material';
import { statusLabel, statusTone } from './status';

const DOT = { success: 'success.main', info: 'info.main', warning: 'warning.main', error: 'error.main', neutral: 'text.disabled' };

export default function StatusDot({ status, label, size = 'medium', sx }) {
  const tone = statusTone(status);
  const small = size === 'small';
  return (
    <Box
      component="span"
      role="status"
      sx={{
        display: 'inline-flex', alignItems: 'center', gap: 0.75, whiteSpace: 'nowrap',
        fontSize: small ? 11 : 12, fontWeight: 500, color: 'text.primary', ...sx,
      }}
    >
      <Box component="span" aria-hidden sx={{ width: small ? 6 : 7, height: small ? 6 : 7, borderRadius: '50%', bgcolor: DOT[tone], flexShrink: 0 }} />
      {label ?? statusLabel(status)}
    </Box>
  );
}
