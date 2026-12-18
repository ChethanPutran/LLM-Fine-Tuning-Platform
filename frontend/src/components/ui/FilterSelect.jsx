// One filter of a filter bar: a small labelled select over { id, label } options, with an optional "all" entry ('').
import { MenuItem, TextField } from '@mui/material';

export default function FilterSelect({ label, value, onChange, options, allLabel, minWidth = 160 }) {
  return (
    <TextField select size="small" label={label} value={value} onChange={(e) => onChange(e.target.value)} sx={{ minWidth }}
      slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}
    >
      {allLabel && <MenuItem value="">{allLabel}</MenuItem>}
      {options.map((o) => <MenuItem key={o.id} value={o.id}>{o.label}</MenuItem>)}
    </TextField>
  );
}
