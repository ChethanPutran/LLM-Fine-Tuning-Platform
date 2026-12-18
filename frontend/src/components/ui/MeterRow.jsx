// A labelled horizontal meter: a label on the left (optional), a bar filled to `value` (0..1) and a figure on the
// right. For scores, shares, memory and quota use. look="design": 11 px grey label, light track, 28 px figure.
import { Box, Typography } from '@mui/material';

export default function MeterRow({ label, value, text, labelWidth = 70, height = 6, color = 'primary.main', look }) {
  const pct = Math.max(0, Math.min(1, Number(value) || 0)) * 100;
  const design = look === 'design';
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
      {label != null && <Typography noWrap sx={{ fontSize: design ? 11 : 12, lineHeight: design ? 'normal' : undefined, color: 'text.secondary', width: labelWidth, flexShrink: 0 }}>{label}</Typography>}
      <Box sx={{ flexGrow: 1, height, borderRadius: height / 2, bgcolor: design ? 'gridline' : 'action.hover', overflow: 'hidden' }} role="meter" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100} aria-label={typeof label === 'string' ? label : undefined}>
        <Box sx={{ width: `${pct}%`, height, borderRadius: height / 2, bgcolor: color }} />
      </Box>
      {text != null && <Typography sx={{ fontSize: 12, lineHeight: design ? 'normal' : undefined, minWidth: design ? 28 : 32, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{text}</Typography>}
    </Box>
  );
}
