// The selected data step: its settings (fields from GET /data-pipelines/steps), what it produced, and the diagnostics
// the last preview reported for it.
import { Alert, Box, Divider, Typography } from '@mui/material';
import { Panel, StatusDot } from '../../components/ui';
import SchemaFields from '../../components/ui/SchemaFields.jsx';
import { formatTime } from '../../utils/format';
import { categoryColor } from './categories';

const Row = ({ label, children }) => (
  <Box sx={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
    <Typography variant="caption">{label}</Typography>
    <Typography sx={{ fontSize: 12 }}>{children}</Typography>
  </Box>
);

export default function StepInspector({ node, spec, stats, diagnostics, onChange, optionsFor }) {
  if (!node) {
    return <Panel title="Step"><Typography variant="body2" color="text.secondary">Select a step on the graph.</Typography></Panel>;
  }
  const num = (v) => (typeof v === 'number' ? v.toLocaleString() : '—');
  return (
    <Panel
      title={(
        <Box component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 1 }}>
          <Box component="span" sx={{ width: 8, height: 8, borderRadius: '2px', bgcolor: categoryColor(spec?.category) }} />
          {node.title}
        </Box>
      )}
      actions={spec && <Typography variant="caption" sx={{ textTransform: 'capitalize' }}>{spec.category}</Typography>}
    >
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
        {spec?.description && <Typography variant="caption">{spec.description}</Typography>}
        <SchemaFields fields={spec?.fields} values={node.settings} optionsFor={optionsFor} onChange={(settings) => onChange({ ...node, settings })} />
        <Divider />
        <Typography variant="overline" color="text.secondary">Step output</Typography>
        <Row label="Rows in">{num(stats?.rows_in)}</Row>
        <Row label="Rows out">{num(stats?.rows_out)}</Row>
        <Row label="Cached">
          {stats?.cached_at ? <StatusDot size="small" status="completed" label={`Yes, ${formatTime(stats.cached_at)}`} /> : 'No'}
        </Row>
        {diagnostics.map((d) => (
          <Alert key={d.message} severity={d.severity === 'error' ? 'error' : 'warning'} sx={{ fontSize: 12 }}>{d.message}</Alert>
        ))}
      </Box>
    </Panel>
  );
}
