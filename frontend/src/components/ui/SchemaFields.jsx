// A compact form for fields described by the backend in the stage-catalog field schema
// ({ key, label, type, options, default, min, max, step, help }), as the data-step and automation catalogs serve them.
// Values not set yet show the field's default. `optionsFor(field)` may supply options for a select the backend
// leaves open (e.g. a dataset picker filled from GET /datasets).
import { FormControlLabel, MenuItem, Slider, Stack, Switch, TextField, Typography } from '@mui/material';

const optionList = (field, optionsFor) => {
  const raw = (optionsFor && optionsFor(field)) || field.options || [];
  return raw.map((o) => (typeof o === 'object' ? { value: o.value ?? o.id, label: o.label ?? o.name ?? String(o.value ?? o.id), disabled: o.disabled } : { value: o, label: String(o) }));
};

function Field({ field, value, onChange, optionsFor, disabled }) {
  const current = value === undefined || value === null ? field.default ?? '' : value;
  const common = { size: 'small', fullWidth: true, label: field.label, disabled, helperText: field.help || field.description };
  if (field.type === 'boolean' || field.type === 'checkbox') {
    return (
      <FormControlLabel
        control={<Switch size="small" checked={Boolean(current)} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />}
        label={<Typography variant="body2">{field.label}</Typography>}
      />
    );
  }
  if (field.type === 'select') {
    const options = optionList(field, optionsFor);
    return (
      <TextField select {...common} value={options.some((o) => o.value === current) ? current : ''} onChange={(e) => onChange(e.target.value)}>
        {options.length === 0 && <MenuItem disabled value="">No options</MenuItem>}
        {options.map((o) => <MenuItem key={String(o.value)} value={o.value} disabled={o.disabled}>{o.label}</MenuItem>)}
      </TextField>
    );
  }
  if (field.type === 'slider' && typeof field.min === 'number' && typeof field.max === 'number') {
    return (
      <Stack spacing={0.25}>
        <Typography variant="caption">{field.label}: {String(current)}</Typography>
        <Slider size="small" min={field.min} max={field.max} step={field.step ?? 1} value={Number(current) || 0}
                disabled={disabled} onChange={(_, v) => onChange(v)} aria-label={field.label} />
      </Stack>
    );
  }
  const numeric = field.type === 'number' || field.type === 'slider';
  return (
    <TextField
      {...common}
      type={numeric ? 'number' : 'text'}
      value={current}
      onChange={(e) => onChange(numeric && e.target.value !== '' ? Number(e.target.value) : e.target.value)}
      slotProps={{ htmlInput: { min: field.min, max: field.max, step: field.step } }}
    />
  );
}

export default function SchemaFields({ fields, values, onChange, optionsFor, disabled }) {
  if (!fields?.length) return null;
  return (
    <Stack spacing={1.5}>
      {fields.map((f) => (
        <Field key={f.key} field={f} value={values?.[f.key]} optionsFor={optionsFor} disabled={disabled}
               onChange={(v) => onChange({ ...(values || {}), [f.key]: v })} />
      ))}
    </Stack>
  );
}
