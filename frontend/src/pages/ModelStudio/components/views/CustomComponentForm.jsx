// The editor of a custom component (d21 "ComponentLibrary"): name, category, ports, parameters, __init__ and forward
// sources and the shape rule; save as a draft, run the sandboxed test and register it.
import { useState } from 'react';
import { Alert, Box, Button, IconButton, MenuItem, TextField, Typography } from '@mui/material';
import { Add, DeleteOutline } from '@mui/icons-material';
import { isPreview } from '../../../../services/contractPreview';
import { PLANNED_NOTICE, errorText, shapeText } from './viewUtils.js';
import {
  createCustomComponent, deleteCustomComponent, registerCustomComponent, testCustomComponent, updateCustomComponent,
} from '../../api.js';

const mono = { '& .MuiInputBase-input': { fontFamily: 'monospace', fontSize: 12 } };

const Section = ({ label, children, action }) => (
  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
    <Box sx={{ display: 'flex', alignItems: 'center' }}>
      <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', textTransform: 'uppercase', letterSpacing: 0.4, flex: 1 }}>{label}</Typography>
      {action}
    </Box>
    {children}
  </Box>
);

const toForm = (c, category) => ({
  name: c?.name || '',
  category: c?.category || category || '',
  ports: (c?.ports || []).map((p) => ({ ...p })),
  params: (c?.params || []).map((p) => ({ ...p, default: p.default == null ? '' : String(p.default) })),
  init_source: c?.init_source || '',
  forward_source: c?.forward_source || '',
  shape_rule: c?.shape_rule || '',
});

const parseDefault = (type, text) => {
  if (text === '') return null;
  if (type === 'int' || type === 'float') return Number.isNaN(Number(text)) ? text : Number(text);
  if (type === 'bool') return text === 'true';
  return text;
};

const testText = (t) =>
  t.ok
    ? `Test passed: ${Object.values(t.input_shapes || {}).map(shapeText).join(', ')} → ${Object.values(t.output_shapes || {}).map(shapeText).join(', ')} · ${t.parameters} params${t.matches_rule ? ', matches the shape rule' : ', does NOT match the shape rule'} · ${t.seconds}s`
    : `Test failed: ${t.error || 'shapes differ from the rule'}`;

export default function CustomComponentForm({ component, categories, defaultCategory, onSaved, onDeleted, onPreview }) {
  const [form, setForm] = useState(() => toForm(component, defaultCategory));
  const [busy, setBusy] = useState(null);
  const [notice, setNotice] = useState(null);
  const [test, setTest] = useState(component?.last_test || null);
  const set = (patch) => setForm((f) => ({ ...f, ...patch }));
  const setRow = (list, i, patch) => set({ [list]: form[list].map((r, j) => (j === i ? { ...r, ...patch } : r)) });
  const removeRow = (list, i) => set({ [list]: form[list].filter((_, j) => j !== i) });
  const body = () => ({ ...form, params: form.params.map((p) => ({ ...p, default: parseDefault(p.type, p.default) })) });

  const run = (label, call, done) => {
    setBusy(label);
    setNotice(null);
    call()
      .then((r) => {
        if (isPreview(r)) {
          setNotice({ severity: 'warning', text: PLANNED_NOTICE });
          onPreview?.();
        }
        done?.(r, isPreview(r));
      })
      .catch((err) => setNotice({ severity: 'error', text: errorText(err) }))
      .finally(() => setBusy(null));
  };

  const id = component?.id;
  return (
    <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', gap: 1.5 }}>
      <TextField size="small" label="Name" value={form.name} onChange={(e) => set({ name: e.target.value })} sx={mono} helperText="Class name (a Python identifier)" />
      <TextField select size="small" label="Category" value={categories.some((c) => c.id === form.category) ? form.category : ''} onChange={(e) => set({ category: e.target.value })}>
        {categories.map((c) => <MenuItem key={c.id} value={c.id}>{c.label}</MenuItem>)}
      </TextField>

      <Section
        label="Ports"
        action={
          <>
            <Button size="small" startIcon={<Add />} onClick={() => set({ ports: [...form.ports, { direction: 'in', name: '', shape: '' }] })}>In</Button>
            <Button size="small" startIcon={<Add />} onClick={() => set({ ports: [...form.ports, { direction: 'out', name: '', shape: '' }] })}>Out</Button>
          </>
        }
      >
        {form.ports.map((p, i) => (
          <Box key={i} sx={{ display: 'flex', gap: 0.75, alignItems: 'center' }}>
            <Typography sx={{ fontSize: 10, width: 26, fontWeight: 600, color: p.direction === 'in' ? 'info.main' : 'success.main' }}>{p.direction}</Typography>
            <TextField size="small" placeholder="name" value={p.name} onChange={(e) => setRow('ports', i, { name: e.target.value })} sx={{ width: 70, ...mono }} />
            <TextField size="small" placeholder="symbolic shape" value={p.shape} onChange={(e) => setRow('ports', i, { shape: e.target.value })} sx={{ flex: 1, ...mono }} />
            <IconButton size="small" aria-label="Remove port" onClick={() => removeRow('ports', i)}><DeleteOutline fontSize="small" /></IconButton>
          </Box>
        ))}
      </Section>

      <Section label="Parameters" action={<Button size="small" startIcon={<Add />} onClick={() => set({ params: [...form.params, { name: '', type: '', default: '' }] })}>Add</Button>}>
        {form.params.map((p, i) => (
          <Box key={i} sx={{ display: 'flex', gap: 0.75, alignItems: 'center' }}>
            <TextField size="small" placeholder="name" value={p.name} onChange={(e) => setRow('params', i, { name: e.target.value })} sx={{ flex: 1, ...mono }} />
            <TextField size="small" placeholder="type" value={p.type} onChange={(e) => setRow('params', i, { type: e.target.value })} sx={{ width: 60, ...mono }} />
            <TextField size="small" placeholder="default" value={p.default} onChange={(e) => setRow('params', i, { default: e.target.value })} sx={{ width: 70, ...mono }} />
            <IconButton size="small" aria-label="Remove parameter" onClick={() => removeRow('params', i)}><DeleteOutline fontSize="small" /></IconButton>
          </Box>
        ))}
      </Section>

      <TextField multiline minRows={2} size="small" label="__init__ (layers it owns)" value={form.init_source} onChange={(e) => set({ init_source: e.target.value })} sx={mono} />
      <TextField multiline minRows={5} size="small" label="forward" value={form.forward_source} onChange={(e) => set({ forward_source: e.target.value })} sx={mono} />
      <TextField size="small" label="Shape rule" value={form.shape_rule} onChange={(e) => set({ shape_rule: e.target.value })} sx={mono} />

      {test && <Alert severity={test.ok && test.matches_rule ? 'success' : 'error'} icon={false} sx={{ fontSize: 12 }}>{testText(test)}</Alert>}
      {notice && <Alert severity={notice.severity} sx={{ fontSize: 12 }}>{notice.text}</Alert>}

      <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
        <Button
          size="small"
          variant="outlined"
          disabled={Boolean(busy) || !form.name}
          onClick={() => run('save', () => (id ? updateCustomComponent(id, body()) : createCustomComponent(body())), (r, preview) => !preview && onSaved(r))}
        >
          Save Draft
        </Button>
        <Button size="small" variant="outlined" disabled={Boolean(busy) || !id} onClick={() => run('test', () => testCustomComponent(id), (r) => setTest(r))}>
          Run Test
        </Button>
        <Box sx={{ flex: 1 }} />
        {id && (
          <IconButton size="small" aria-label="Delete component" disabled={Boolean(busy)} onClick={() => run('delete', () => deleteCustomComponent(id), (_, preview) => !preview && onDeleted(id))}>
            <DeleteOutline fontSize="small" />
          </IconButton>
        )}
        <Button
          size="small"
          variant="contained"
          disabled={Boolean(busy) || !id || !(test?.ok && test?.matches_rule) || component?.status === 'registered'}
          title={test?.ok ? '' : 'Run a passing test first'}
          onClick={() => run('register', () => registerCustomComponent(id), (r, preview) => !preview && onSaved(r))}
        >
          {component?.status === 'registered' ? 'Registered' : 'Register'}
        </Button>
      </Box>
    </Box>
  );
}
