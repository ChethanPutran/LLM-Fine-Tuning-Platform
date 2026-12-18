// A small rounded state label (a model's stage, a rollout's state): tinted background, coloured text. The tone says
// which tint; the label always carries the meaning, never the colour alone.
import { Box } from '@mui/material';
import { alpha, useTheme } from '@mui/material/styles';

// The design's tints in light mode; dark mode derives them from the palette.
const LIGHT = {
  info: ['#EEF5FF', '#0058B8'],
  success: ['#E6F4EA', '#1E7B34'],
  warning: ['#FFF3E0', '#9A4A00'],
  error: ['#FDECEC', '#C41E1E'],
  neutral: ['#F2F2F4', '#636366'],
};

export default function Pill({ tone = 'neutral', label }) {
  const theme = useTheme();
  const [bg, fg] = theme.palette.mode === 'light'
    ? LIGHT[tone] || LIGHT.neutral
    : tone === 'neutral'
      ? [alpha(theme.palette.text.secondary, 0.16), theme.palette.text.secondary]
      : [alpha(theme.palette[tone].main, 0.18), theme.palette[tone].main];
  return (
    <Box component="span" sx={{ display: 'inline-block', px: 1, py: '2px', borderRadius: '10px', bgcolor: bg, color: fg, fontSize: 11, lineHeight: 1.4, whiteSpace: 'nowrap' }}>
      {label}
    </Box>
  );
}
