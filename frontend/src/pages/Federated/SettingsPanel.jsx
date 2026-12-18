// Federated settings, as the backend's options describe them: aggregation methods, limits and privacy switches.
import { useState } from 'react';
import { Box, Button, Paper, Slider, Switch, TextField, Typography } from '@mui/material';
import SegmentedControl from '../../components/ui/SegmentedControl';

const Field = ({ label, children, hint }) => (
  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
    <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary' }}>{label}</Typography>
    {children}
    {hint && <Typography variant="caption" color="text.secondary">{hint}</Typography>}
  </Box>
);

export default function SettingsPanel({ job, options, busy, onSave }) {
  const [edit, setEdit] = useState(null);
  const s = edit ?? job.settings;
  const set = (patch) => setEdit({ ...s, ...patch });
  const lim = (k) => options.limits[k] || {};
  const toggleValue = (key) => (key === 'differential_privacy' ? s.differential_privacy.enabled : Boolean(s[key]));
  const setToggle = (key, on) => (key === 'differential_privacy'
    ? set({ differential_privacy: { ...s.differential_privacy, enabled: on } })
    : set({ [key]: on }));
  const sites = Math.round(job.sites.length * s.client_fraction);
  const number = (key, label) => (
    <Field label={label}>
      <TextField size="small" type="number" value={s[key]} onChange={(e) => set({ [key]: Number(e.target.value) })}
                 slotProps={{ htmlInput: { min: lim(key).min, max: lim(key).max, step: lim(key).step, 'aria-label': label } }} />
    </Field>
  );
  return (
    <Paper variant="outlined" sx={{ width: 300, flexShrink: 0, borderRadius: '10px', alignSelf: 'flex-start' }}>
      <Box sx={{ height: 48, px: 2, display: 'flex', alignItems: 'center', borderBottom: 1, borderColor: 'divider' }}>
        <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }}>Federated settings</Typography>
        <Button size="small" disabled={!edit || busy} onClick={() => { onSave(s); setEdit(null); }}>Save</Button>
      </Box>
      <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', gap: 1.75 }}>
        <Field label="Aggregation" hint={options.aggregation.find((a) => a.value === s.aggregation)?.description}>
          <SegmentedControl ariaLabel="Aggregation" value={s.aggregation} onChange={(v) => set({ aggregation: v })}
                            options={options.aggregation.map((a) => ({ id: a.value, label: a.label, disabled: a.disabled }))} />
        </Field>
        {number('rounds', 'Rounds')}
        <Field label="Client fraction per round" hint={`${sites} of ${job.sites.length} sites take part in each round`}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, px: 0.5 }}>
            <Slider size="small" value={s.client_fraction} min={lim('client_fraction').min ?? 0} max={lim('client_fraction').max ?? 1}
                    step={lim('client_fraction').step ?? 0.1} onChange={(_, v) => set({ client_fraction: v })} aria-label="Client fraction" />
            <Typography sx={{ fontSize: 12, width: 28 }}>{s.client_fraction.toFixed(1)}</Typography>
          </Box>
        </Field>
        {number('local_epochs', 'Local epochs per round')}
        {options.privacy_toggles.map((t) => (
          <Box key={t.key} sx={{ display: 'flex', gap: 1, alignItems: 'flex-start' }}>
            <Switch size="small" checked={toggleValue(t.key)} onChange={(e) => setToggle(t.key, e.target.checked)} slotProps={{ input: { 'aria-label': t.label } }} />
            <Box>
              <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{t.label}</Typography>
              <Typography variant="caption" color="text.secondary">{t.description}</Typography>
            </Box>
          </Box>
        ))}
        {s.differential_privacy.enabled && (
          <Field label="Privacy budget ε" hint={job.epsilon_spent != null ? `Spent so far: ε ${job.epsilon_spent}` : undefined}>
            <Typography sx={{ fontSize: 13 }}>{s.differential_privacy.epsilon} · δ {s.differential_privacy.delta}</Typography>
          </Field>
        )}
      </Box>
    </Paper>
  );
}
