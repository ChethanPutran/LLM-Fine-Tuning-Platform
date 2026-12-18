// "Add secret": name, write-only value, scope and stages.
import { useState } from 'react';
import { Box, Button, TextField, Typography } from '@mui/material';
import { Panel } from '../../components/ui';
import SecretAccessFields from './SecretAccessFields';

const EMPTY = { name: '', value: '', scope: 'project', execution_id: null, stages: [] };
const NAME = /^[A-Z][A-Z0-9_]*$/;

export default function AddSecretForm({ stages, runs, onAdd, nameRef }) {
  const [form, setForm] = useState(EMPTY);
  const nameOk = NAME.test(form.name);
  const ready = nameOk && form.value && form.stages.length && (form.scope === 'project' || form.execution_id);
  const submit = async () => {
    if (await onAdd(form)) setForm(EMPTY);
  };
  return (
    <Panel title="Add secret" bodySx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
      <TextField
        size="small" label="Name" inputRef={nameRef} value={form.name}
        error={Boolean(form.name) && !nameOk}
        helperText={form.name && !nameOk ? 'Upper case letters, digits and _ , starting with a letter' : ' '}
        slotProps={{ htmlInput: { style: { fontFamily: 'monospace' } } }}
        onChange={(e) => setForm({ ...form, name: e.target.value.toUpperCase() })}
      />
      <TextField
        size="small" label="Value" type="password" placeholder="Paste value" autoComplete="off" value={form.value}
        onChange={(e) => setForm({ ...form, value: e.target.value })}
      />
      <SecretAccessFields value={form} onChange={setForm} stages={stages} runs={runs} />
      <Typography variant="caption" color="text.secondary">Values are injected into runs at start and never shown again.</Typography>
      <Box sx={{ display: 'flex', gap: 1, justifyContent: 'flex-end' }}>
        <Button onClick={() => setForm(EMPTY)}>Cancel</Button>
        <Button variant="contained" disabled={!ready} onClick={submit}>Add</Button>
      </Box>
    </Panel>
  );
}
