// A macOS segmented control: a small exclusive choice between a few options ({ id, label, disabled? }).
import { ToggleButton, ToggleButtonGroup } from '@mui/material';

export default function SegmentedControl({ options, value, onChange, ariaLabel, sx }) {
  return (
    <ToggleButtonGroup
      size="small"
      exclusive
      value={value}
      aria-label={ariaLabel}
      onChange={(_, next) => { if (next !== null) onChange(next); }}
      sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12, textTransform: 'none', lineHeight: 1.6 }, ...sx }}
    >
      {options.map((o) => (
        <ToggleButton key={String(o.id)} value={o.id} disabled={o.disabled}>{o.label}</ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}
