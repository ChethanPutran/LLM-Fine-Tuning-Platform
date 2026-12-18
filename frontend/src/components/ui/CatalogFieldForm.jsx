// The fields of one stage from the stage catalog (GET /pipelines/stages) as a compact form outside the pipeline
// builder: artifact fields pick a stored artifact (or take a typed path), numbers and text use the catalog's defaults.
import { Autocomplete, MenuItem, Stack, TextField } from '@mui/material';

export default function CatalogFieldForm({ fields, values, onChange, artifacts = [] }) {
  const set = (key, value) => onChange({ ...values, [key]: value });
  return (
    <Stack spacing={1.75}>
      {fields.map((f) => {
        if (f.type === 'artifact') {
          const options = artifacts
            .filter((a) => !f.accept?.length || f.accept.includes(a.kind))
            .map((a) => a.uri);
          return (
            <Autocomplete key={f.key} freeSolo size="small" options={[...new Set(options)]} value={values[f.key] || ''}
                          onInputChange={(_, v) => set(f.key, v)}
                          renderInput={(params) => <TextField {...params} label={f.label} helperText={f.helperText} />} />
          );
        }
        if (f.type === 'select') {
          return (
            <TextField key={f.key} select size="small" label={f.label} helperText={f.helperText} value={values[f.key] ?? ''}
                       onChange={(e) => set(f.key, e.target.value)}>
              {(f.options || []).map((o) => (
                <MenuItem key={String(o.value)} value={o.value} disabled={o.disabled}>{o.label}{o.note ? ` (${o.note})` : ''}</MenuItem>
              ))}
            </TextField>
          );
        }
        if (f.type === 'number') {
          return (
            <TextField key={f.key} size="small" type="number" label={f.label} helperText={f.helperText}
                       value={values[f.key] ?? ''} slotProps={{ htmlInput: { min: f.min ?? undefined, max: f.max ?? undefined, step: f.step ?? 'any' } }}
                       onChange={(e) => set(f.key, e.target.value === '' ? null : Number(e.target.value))} />
          );
        }
        return (
          <TextField key={f.key} size="small" label={f.label} helperText={f.helperText} value={values[f.key] ?? ''}
                     onChange={(e) => set(f.key, e.target.value)} />
        );
      })}
    </Stack>
  );
}
