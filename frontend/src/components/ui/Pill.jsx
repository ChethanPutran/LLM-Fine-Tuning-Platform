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

// `shape="tag"`: the designs' square-ish semibold action chip (audit log), with its own light tints.
const TAG_LIGHT = {
  info: ['#E8F1FF', '#0058B8'],
  success: ['#E6F4EA', '#1E7B34'],
  warning: ['#FFF4E5', '#8A3D00'],
  error: ['#FDECEC', '#C41E1E'],
  neutral: ['#F0F0F2', '#1D1D1F'],
};

export default function Pill({ tone = 'neutral', label, shape = 'pill' }) {
  const theme = useTheme();
  const tag = shape === 'tag';
  const tints = tag ? TAG_LIGHT : LIGHT;
  const [bg, fg] = theme.palette.mode === 'light'
    ? tints[tone] || tints.neutral
    : tone === 'neutral'
      ? [alpha(theme.palette.text.secondary, 0.16), theme.palette.text.secondary]
      : [alpha(theme.palette[tone].main, 0.18), theme.palette[tone].main];
  return (
    <Box
      component="span"
      sx={{
        display: tag ? 'inline' : 'inline-block', px: tag ? '7px' : 1, py: '2px', borderRadius: tag ? '4px' : '10px', bgcolor: bg, color: fg,
        fontSize: 11, fontWeight: tag ? 600 : 400, lineHeight: tag ? 'inherit' : 1.4, whiteSpace: 'nowrap',
      }}
    >
      {label}
    </Box>
  );
}
