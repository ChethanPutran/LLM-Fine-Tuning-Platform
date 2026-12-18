// A status as a coloured dot and a label (never colour alone), the redesign's one status indicator.
import { Box } from '@mui/material';
import { TONE_COLOR, statusLabel, statusTone } from './status';

export default function StatusDot({ status, label, tone: toneProp, size = 'medium', sx }) {
  // `tone` (success, info, warning, error, neutral) overrides the tone looked up from `status`.
  const tone = toneProp || statusTone(status);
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
      <Box component="span" aria-hidden sx={{ width: small ? 6 : 7, height: small ? 6 : 7, borderRadius: '50%', bgcolor: TONE_COLOR[tone], flexShrink: 0 }} />
      {label ?? statusLabel(status)}
    </Box>
  );
}
