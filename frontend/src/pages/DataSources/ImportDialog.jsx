// Import a hub dataset: its configs, splits, columns, size and licence, as a new dataset or a new version of one.
import { useState } from 'react';
import {
  Alert, Box, Button, Checkbox, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, LinearProgress,
  MenuItem, TextField, Typography,
} from '@mui/material';
import ActionNotice from '../../components/ui/ActionNotice';
import KeyValueGrid from '../../components/ui/KeyValueGrid';
import useApiData from '../../hooks/useApiData';
import usePlannedAction from '../../hooks/usePlannedAction';
import { formatBytes } from '../../utils/format';
import { getHubDetails, listDatasets, startImport } from './api';

export default function ImportDialog({ providerId, item, onClose }) {
  const details = useApiData(() => getHubDetails(providerId, item.ref), `${providerId}|${item.ref}`);
  const datasets = useApiData(listDatasets);
  const [form, setForm] = useState({ config: null, splits: null, target: '', name: item.ref.split('/').pop() });
  const action = usePlannedAction();
  const d = details.data;
  const config = form.config ?? d?.configs?.[0]?.name ?? '';
  const configSplits = d?.configs?.find((c) => c.name === config)?.splits || [];
  const splits = form.splits ?? configSplits.map((s) => s.name);
  const toggle = (name) => setForm((f) => {
    const cur = f.splits ?? configSplits.map((s) => s.name);
    return { ...f, splits: cur.includes(name) ? cur.filter((x) => x !== name) : [...cur, name] };
  });

  const submit = () => action.run(
    () => startImport(providerId, {
      ref: item.ref, config: config || null, splits, dataset_id: form.target || null, name: form.target ? null : form.name,
    }),
    (res) => `Import started (job ${res.job_id}). The dataset appears under Datasets when it finishes.`,
  );

  return (
    <Dialog open onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle sx={{ fontSize: 15 }}>Import {item.ref}</DialogTitle>
      <DialogContent sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        {details.loading && <LinearProgress />}
        {details.error && <Alert severity="error">{details.error}</Alert>}
        {d && (
          <>
            <KeyValueGrid rows={[
              { label: 'Size', value: formatBytes(d.size_bytes) },
              { label: 'Licence', value: d.license || 'not stated' },
              { label: 'Columns', value: d.columns.map((c) => `${c.name} (${c.type})`).join(', ') },
              { label: 'Access', value: d.gated ? 'gated: accept the terms on the hub first' : 'open' },
              { label: 'Remote code', value: d.has_remote_code ? 'present; it is never run' : 'none' },
            ]} />
            <TextField select size="small" label="Configuration" value={config} onChange={(e) => setForm({ ...form, config: e.target.value, splits: null })}>
              {d.configs.map((c) => <MenuItem key={c.name} value={c.name}>{c.name}</MenuItem>)}
            </TextField>
            <Box>
              <Typography variant="caption" color="text.secondary">Splits</Typography>
              <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                {configSplits.map((s) => (
                  <FormControlLabel key={s.name} control={<Checkbox size="small" checked={splits.includes(s.name)} onChange={() => toggle(s.name)} />}
                                    label={`${s.name}${s.rows != null ? ` · ${s.rows.toLocaleString()} rows` : ''}`} />
                ))}
              </Box>
            </Box>
            <TextField select size="small" label="Import as" value={form.target} onChange={(e) => setForm({ ...form, target: e.target.value })}>
              <MenuItem value="">A new dataset</MenuItem>
              {(datasets.data || []).map((ds) => <MenuItem key={ds.id} value={ds.id}>A new version of {ds.name}</MenuItem>)}
            </TextField>
            {!form.target && <TextField size="small" label="Dataset name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />}
          </>
        )}
        <ActionNotice notice={action.notice} onClose={action.clear} />
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
        <Button variant="contained" disabled={!d || action.busy || (!form.target && !form.name)} onClick={submit}>Import</Button>
      </DialogActions>
    </Dialog>
  );
}
