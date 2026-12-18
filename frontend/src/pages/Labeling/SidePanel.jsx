// The labeling workspace's right column: the model's suggestion, the labelers and their agreement, shortcuts, export
// and saving the labels as a dataset version.
import { Avatar, Box, Button, MenuItem, Paper, TextField, Typography } from '@mui/material';
import MeterRow from '../../components/ui/MeterRow';
import StatusDot from '../../components/ui/StatusDot';

const RATING_STATUS = { poor: 'failed', fair: 'paused', good: 'healthy', excellent: 'healthy' };
const AGREEMENT = { cohen_kappa: 'Agreement (Cohen’s κ)' };
const AVATAR = ['#E07A00', '#8E44AD', '#20A0E0', '#28A745'];

const Section = ({ title, children }) => (
  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
    <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary' }}>{title}</Typography>
    {children}
  </Box>
);

export default function SidePanel({ task, item, exportFormat, onExportFormat, onExport, onSave, onDisagreements, busy }) {
  const s = item?.suggestion;
  const keys = task.classes.map((c) => c.key);
  return (
    <Paper variant="outlined" sx={{ width: 290, flexShrink: 0, borderRadius: '10px', display: 'flex', flexDirection: 'column' }}>
      <Box sx={{ height: 48, px: 2, display: 'flex', alignItems: 'center', borderBottom: 1, borderColor: 'divider' }}>
        <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }} noWrap>{item?.file_name || '—'}</Typography>
        {item && <Typography variant="caption" color="text.secondary">{item.position.toLocaleString()} of {item.total.toLocaleString()}</Typography>}
      </Box>
      <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', gap: 2 }}>
        {s && (
          <Section title="Model suggestion">
            <Paper variant="outlined" sx={{ p: 1.25, display: 'flex', flexDirection: 'column', gap: 0.75 }}>
              <Box sx={{ display: 'flex' }}>
                <Typography sx={{ fontSize: 12, fontWeight: 600, flexGrow: 1 }}>{s.label}</Typography>
                <Typography sx={{ fontSize: 12 }}>{s.confidence.toFixed(2)}</Typography>
              </Box>
              {s.scores.map((sc) => <MeterRow key={sc.label} label={sc.label} value={sc.score} text={sc.score.toFixed(2)} />)}
              <Typography variant="caption" color="text.secondary">{s.reason}</Typography>
            </Paper>
          </Section>
        )}
        <Section title="Labelers">
          {task.labelers.map((l, i) => (
            <Box key={l.user_id} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Avatar sx={{ width: 22, height: 22, fontSize: 10, fontWeight: 700, bgcolor: AVATAR[i % AVATAR.length] }}>{l.initials}</Avatar>
              <Typography sx={{ fontSize: 12, flexGrow: 1 }}>{l.name}</Typography>
              <Typography variant="caption" color="text.secondary">{l.labelled.toLocaleString()} labelled</Typography>
            </Box>
          ))}
          {task.agreement && (
            <Box sx={{ display: 'flex', justifyContent: 'space-between', pt: 0.5 }}>
              <Typography variant="caption" color="text.secondary">{AGREEMENT[task.agreement.metric] || task.agreement.metric}</Typography>
              <StatusDot size="small" status={RATING_STATUS[task.agreement.rating]} label={`${task.agreement.value.toFixed(2)} ${task.agreement.rating}`} />
            </Box>
          )}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <Typography variant="caption" color="text.secondary">Disagreements to review</Typography>
            <Button size="small" sx={{ minWidth: 0, fontSize: 12 }} disabled={!task.disagreements} onClick={onDisagreements}>{task.disagreements}</Button>
          </Box>
        </Section>
        <Section title="Shortcuts">
          <Typography variant="caption" color="text.secondary">
            {keys.length ? `${keys[0]}–${keys[keys.length - 1]} class · ` : ''}S skip · ↵ submit · ⌘Z undo
          </Typography>
        </Section>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1, borderTop: 1, borderColor: 'divider', pt: 1.5 }}>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <TextField select size="small" value={exportFormat} onChange={(e) => onExportFormat(e.target.value)} sx={{ flexGrow: 1 }}
                       slotProps={{ htmlInput: { 'aria-label': 'Export format' } }}>
              {task.export_formats.map((f) => <MenuItem key={f.value} value={f.value}>{f.label}</MenuItem>)}
            </TextField>
            <Button variant="outlined" size="small" disabled={busy || !exportFormat} onClick={onExport}>Export</Button>
          </Box>
          <Button variant="outlined" size="small" disabled={busy} onClick={onSave}>Save as Dataset Version…</Button>
        </Box>
      </Box>
    </Paper>
  );
}
