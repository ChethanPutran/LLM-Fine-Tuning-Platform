// The macOS segmented control: a row of exclusive choices (filters, tabs of a pane, a source picker).
import { ToggleButton, ToggleButtonGroup } from '@mui/material';

/** `options`: [{ value, label, disabled? }]. `onChange(value)` gets the chosen value; a click on the chosen one keeps it. */
export default function Segmented({ value, options, onChange, ariaLabel, sx }) {
  return (
    <ToggleButtonGroup
      exclusive
      size="small"
      value={value}
      aria-label={ariaLabel}
      onChange={(_, next) => { if (next !== null) onChange(next); }}
      sx={{
        flexWrap: 'wrap',
        '& .MuiToggleButton-root': {
          py: 0.25, px: 1.25, fontSize: 12, textTransform: 'none', lineHeight: 1.5, color: 'text.primary',
        },
        '& .MuiToggleButton-root.Mui-selected': { bgcolor: 'background.paper', fontWeight: 600, boxShadow: 1 },
        bgcolor: 'action.hover',
        ...sx,
      }}
    >
      {options.map((o) => (
        <ToggleButton key={String(o.value)} value={o.value} disabled={o.disabled}>{o.label}</ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}
