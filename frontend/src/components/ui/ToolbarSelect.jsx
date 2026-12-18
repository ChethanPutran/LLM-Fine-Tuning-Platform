// A compact select that fits the 52 px toolbar (no floating label; the label is for screen readers).
// options: [{ id, label }].
import { MenuItem, TextField } from '@mui/material';

export default function ToolbarSelect({ value, onChange, options, ariaLabel, minWidth = 140, disabled }) {
  return (
    <TextField
      select size="small" value={value ?? ''} onChange={(e) => onChange(e.target.value)} disabled={disabled || !options.length}
      slotProps={{ htmlInput: { 'aria-label': ariaLabel } }}
      sx={{ minWidth, '& .MuiInputBase-root': { height: 30, fontSize: 13 } }}
    >
      {options.map((o) => <MenuItem key={o.id} value={o.id} sx={{ fontSize: 13 }}>{o.label}</MenuItem>)}
    </TextField>
  );
}
