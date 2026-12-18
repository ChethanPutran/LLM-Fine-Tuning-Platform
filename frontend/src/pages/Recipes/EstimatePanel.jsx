// What a recipe needs: peak memory against the device, time, throughput, cost, parameters, the learning-rate schedule,
// which compute targets it fits on, and suggested changes (applied to the form).
import { Alert, Box, Button, LinearProgress, Paper, Typography } from '@mui/material';
import KeyValueList from '../../components/ui/KeyValueList';
import MeterRow from '../../components/ui/MeterRow';
import XYChart from '../../components/ui/XYChart';

const VERDICT = {
  fits: { mark: '●', color: 'success.main' },
  fits_with_changes: { mark: '●', color: 'warning.main' },
  does_not_fit: { mark: '✕', color: 'error.main' },
  too_slow: { mark: '✕', color: 'error.main' },
};
const BASIS = { dry_run: 'from a dry-run batch', formula: 'rough figure from a formula' };

const millions = (n) => (n >= 1e6 ? `${(n / 1e6).toFixed(1)} M` : n.toLocaleString());

const Section = ({ title, right, children }) => (
  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
    <Box sx={{ display: 'flex' }}>
      <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', flexGrow: 1 }}>{title}</Typography>
      {right}
    </Box>
    {children}
  </Box>
);

export default function EstimatePanel({ estimate, loading, error, onApply, onRefresh }) {
  const e = estimate;
  return (
    <Paper variant="outlined" sx={{ width: 300, flexShrink: 0, borderRadius: '10px', alignSelf: 'flex-start' }}>
      <Box sx={{ height: 48, px: 2, display: 'flex', alignItems: 'center', borderBottom: 1, borderColor: 'divider', gap: 1 }}>
        <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }}>Estimate</Typography>
        {e && <Typography variant="caption" color="text.secondary">{BASIS[e.basis]}</Typography>}
        <Button size="small" onClick={onRefresh} disabled={loading}>Update</Button>
      </Box>
      {loading && <LinearProgress sx={{ height: 2 }} />}
      <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', gap: 2 }}>
        {error && <Alert severity="warning">{error}</Alert>}
        {e && (
          <>
            <Section title="Peak memory" right={<Typography sx={{ fontSize: 12 }}><b>{e.peak_memory_gb} GB</b>{e.device_memory_gb ? ` of ${e.device_memory_gb} GB` : ''}</Typography>}>
              <MeterRow label={null} height={8} value={e.device_memory_gb ? e.peak_memory_gb / e.device_memory_gb : 0}
                        color={e.device_memory_gb && e.peak_memory_gb > e.device_memory_gb ? 'error.main' : 'primary.main'} />
              <Typography variant="caption" color="text.secondary">
                {Object.entries(e.memory_breakdown_gb).map(([k, v]) => `${k} ${v}`).join(' · ')} GB · {e.device_label}
              </Typography>
            </Section>
            <KeyValueList rows={[
              e.minutes_per_run != null && ['Time per run', `≈ ${Math.round(e.minutes_per_run)} min`],
              e.throughput && ['Throughput', `≈ ${e.throughput.value.toLocaleString()} ${e.throughput.unit}`],
              e.cost && ['Cost', `≈ ${e.cost.amount.toLocaleString(undefined, { style: 'currency', currency: e.cost.currency })} (${e.cost.basis})`],
              ['Parameters', `${millions(e.parameters.total)}${e.parameters.trainable === e.parameters.total ? ', all trainable' : `, ${millions(e.parameters.trainable)} trainable`}`],
              ['Effective batch', `${e.effective_batch} · ${e.total_steps.toLocaleString()} steps`],
            ]} />
            {e.lr_schedule.length > 1 && (
              <Section title="Learning rate schedule">
                <XYChart height={90} width={268} series={[{ id: 'lr', label: 'Learning rate', points: e.lr_schedule.map(([x, y]) => ({ x, y, tip: `step ${x}: ${y}` })) }]}
                         ariaLabel="Learning rate by step" />
              </Section>
            )}
            <Section title="Fits on">
              {e.fits.map((f) => (
                <Box key={f.compute_target_id} sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
                  <Typography component="span" sx={{ color: VERDICT[f.verdict].color, width: 12, fontSize: 12 }}>{VERDICT[f.verdict].mark}</Typography>
                  <Typography sx={{ fontSize: 12, flexGrow: 1 }} noWrap title={f.label}>{f.label}</Typography>
                  <Typography variant="caption" color="text.secondary">{f.estimated_minutes != null ? `${Math.round(f.estimated_minutes)} min` : f.note}</Typography>
                </Box>
              ))}
            </Section>
            {e.suggestions.map((s) => (
              <Alert key={s.text} severity="info" icon={false} action={<Button size="small" onClick={() => onApply(s.settings_patch)}>Apply</Button>}>
                {s.text}
              </Alert>
            ))}
          </>
        )}
      </Box>
    </Paper>
  );
}
