// A compact form for fields described by the backend in the stage-catalog field schema
// ({ key, label, type, options, default, min, max, step, help }), as the data-step and automation catalogs serve them.
// Values not set yet show the field's default. `optionsFor(field)` may supply options for a select the backend
// leaves open (e.g. a dataset picker filled from GET /datasets).
// variant 'compact' is the designs' inspector form: a small grey label above a 26 px input. `valueLabels` (by key) is
// the backend's display text of a value: the name of a selected id the options do not list, or a text value in words
// (shown until the field is focused).
import { useState } from 'react';
import { Box, FormControlLabel, InputBase, MenuItem, Select, Slider, Stack, Switch, TextField, Typography } from '@mui/material';

const COMPACT_INPUT = {
  height: 28, fontSize: 12, borderRadius: '5px', border: 1, borderColor: 'line.frame', bgcolor: 'background.paper',
  px: 1, '& input': { p: 0 }, '& .MuiSelect-select': { p: '0 !important', display: 'flex', alignItems: 'center', lineHeight: 'normal' },
  '& fieldset': { display: 'none' },
};

// The design's inputs draw no dropdown arrow.
const NoIcon = () => null;

function CompactField({ field, current, options, valueLabel, onChange, disabled }) {
  const [focused, setFocused] = useState(false);
  let control;
  if (field.type === 'select') {
    const known = options.some((o) => o.value === current);
    control = (
      <Select size="small" variant="standard" disableUnderline IconComponent={NoIcon} value={known || valueLabel ? current : ''} disabled={disabled}
        onChange={(e) => onChange(e.target.value)} inputProps={{ 'aria-label': field.label }} sx={COMPACT_INPUT}
        renderValue={(v) => options.find((o) => o.value === v)?.label ?? valueLabel ?? String(v)}>
        {!known && valueLabel && <MenuItem value={current}>{valueLabel}</MenuItem>}
        {options.map((o) => <MenuItem key={String(o.value)} value={o.value} disabled={o.disabled}>{o.label}</MenuItem>)}
      </Select>
    );
  } else {
    const numeric = field.type === 'number' || field.type === 'slider';
    control = (
      <InputBase
        type={numeric && (focused || !valueLabel) ? 'number' : 'text'}
        value={!focused && valueLabel ? valueLabel : current}
        disabled={disabled}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        onChange={(e) => onChange(numeric && e.target.value !== '' ? Number(e.target.value) : e.target.value)}
        inputProps={{ 'aria-label': field.label, min: field.min, max: field.max, step: field.step }}
        sx={COMPACT_INPUT}
      />
    );
  }
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
      <Typography sx={{ fontSize: 11, color: 'text.secondary', lineHeight: 'normal' }}>{field.label}</Typography>
      {control}
    </Box>
  );
}

const optionList = (field, optionsFor) => {
  const raw = (optionsFor && optionsFor(field)) || field.options || [];
  return raw.map((o) => (typeof o === 'object' ? { value: o.value ?? o.id, label: o.label ?? o.name ?? String(o.value ?? o.id), disabled: o.disabled } : { value: o, label: String(o) }));
};

function Field({ field, value, onChange, optionsFor, disabled, variant, valueLabel }) {
  const current = value === undefined || value === null ? field.default ?? '' : value;
  if (variant === 'compact' && !['boolean', 'checkbox'].includes(field.type) && !(field.type === 'slider' && typeof field.min === 'number')) {
    return <CompactField field={field} current={current} options={optionList(field, optionsFor)} valueLabel={valueLabel} onChange={onChange} disabled={disabled} />;
  }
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

export default function SchemaFields({ fields, values, onChange, optionsFor, disabled, variant = 'standard', valueLabels }) {
  if (!fields?.length) return null;
  return (
    <Stack spacing={variant === 'compact' ? 1 : 1.5}>
      {fields.map((f) => (
        <Field key={f.key} field={f} value={values?.[f.key]} optionsFor={optionsFor} disabled={disabled}
               variant={variant} valueLabel={valueLabels?.[f.key]}
               onChange={(v) => onChange({ ...(values || {}), [f.key]: v })} />
      ))}
    </Stack>
  );
}
