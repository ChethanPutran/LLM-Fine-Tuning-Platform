// A compact select that fits the 52 px toolbar (no floating label; the label is for screen readers).
// options: [{ id, label }]; `placeholder` shows while nothing is chosen (an 'Add …' menu).
import { MenuItem, TextField } from '@mui/material';

export default function ToolbarSelect({ value, onChange, options, ariaLabel, minWidth = 140, disabled, placeholder }) {
  return (
    <TextField
      select size="small" value={value ?? ''} onChange={(e) => onChange(e.target.value)} disabled={disabled || !options.length}
      slotProps={{
        htmlInput: { 'aria-label': ariaLabel },
        select: placeholder ? { displayEmpty: true, renderValue: (v) => options.find((o) => o.id === v)?.label || placeholder } : undefined,
      }}
      sx={{ minWidth, '& .MuiInputBase-root': { height: 30, fontSize: 13 } }}
    >
      {options.map((o) => <MenuItem key={o.id} value={o.id} sx={{ fontSize: 13 }}>{o.label}</MenuItem>)}
    </TextField>
  );
}
