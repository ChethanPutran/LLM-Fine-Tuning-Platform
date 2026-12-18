// A macOS segmented control: a small exclusive choice between a few options ({ id, label, disabled? }).
// `variant="pill"` is the designs' .seg: a grey track with the chosen segment raised in white.
import { ToggleButton, ToggleButtonGroup } from '@mui/material';

const PILL = {
  bgcolor: 'background.track', borderRadius: '7px', p: '2px', gap: '2px',
  '& .MuiToggleButton-root': {
    border: 0, borderRadius: '5px !important', m: '0 !important', py: '3px', px: '10px', fontSize: 12, lineHeight: 'normal',
    color: 'text.primary', textTransform: 'none',
    '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'background.paper', boxShadow: '0 1px 2px rgba(0,0,0,.12)', fontWeight: 600 },
  },
};

export default function SegmentedControl({ options, value, onChange, ariaLabel, sx, variant = 'default' }) {
  const base = variant === 'pill'
    ? PILL
    : { '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12, textTransform: 'none', lineHeight: 1.6 } };
  return (
    <ToggleButtonGroup
      size="small"
      exclusive
      value={value}
      aria-label={ariaLabel}
      onChange={(_, next) => { if (next !== null) onChange(next); }}
      sx={{ ...base, ...sx }}
    >
      {options.map((o) => (
        <ToggleButton key={String(o.id)} value={o.id} disabled={o.disabled}>{o.label}</ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}
