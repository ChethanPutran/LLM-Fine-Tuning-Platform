// Validation (d21 "Validation"): the problems of the edited definition grouped by severity, with the reason, one-click
// fixes, "Fix All Safe" and "Show node". Data: the report of POST /model-studio/validate the studio already holds.
import { Alert, Box, Button, Chip, CircularProgress, Link, Typography } from '@mui/material';
import { ErrorOutline, InfoOutlined, WarningAmber } from '@mui/icons-material';
import ViewFrame from '../../../../components/ui/ViewFrame';
import { plural } from './viewUtils.js';

const GROUPS = [
  { severity: 'error', label: 'Errors', icon: ErrorOutline, color: 'error.main' },
  { severity: 'warning', label: 'Warnings', icon: WarningAmber, color: 'warning.main' },
  { severity: 'info', label: 'Info', icon: InfoOutlined, color: 'info.main' },
];

function Problem({ d, group, nodeLabel, onFix, onSelect }) {
  const Icon = group.icon;
  return (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: '8px', p: 1.25, display: 'flex', flexDirection: 'column', gap: 0.5, bgcolor: 'background.paper' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
        <Icon sx={{ fontSize: 14, color: group.color }} />
        <Typography sx={{ fontSize: 11, fontWeight: 600, color: group.color, textTransform: 'capitalize' }}>{d.severity}</Typography>
        {d.node && <Typography variant="caption" color="text.secondary">· {nodeLabel(d.node)}</Typography>}
        <Box sx={{ flex: 1 }} />
        <Chip size="small" label={d.code} sx={{ height: 18, fontSize: 10, fontFamily: 'monospace' }} />
      </Box>
      <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{d.message}</Typography>
      {d.detail && <Typography variant="body2" color="text.secondary">{d.detail}</Typography>}
      {(d.expected || d.actual) && (
        <Typography variant="caption" sx={{ fontFamily: 'monospace' }}>
          {d.actual && <>got {d.actual}</>}{d.actual && d.expected ? ' · ' : ''}{d.expected && <>expects {d.expected}</>}
        </Typography>
      )}
      <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap', mt: 0.25 }}>
        {(d.fixes || []).map((fix, j) => (
          <Button key={j} size="small" variant={j === 0 ? 'contained' : 'outlined'} onClick={() => onFix(fix.op)} sx={{ textTransform: 'none', py: 0 }}>
            {fix.label}
          </Button>
        ))}
        {d.node && (
          <Link component="button" variant="caption" onClick={() => onSelect(d.node)}>Show node</Link>
        )}
      </Box>
    </Box>
  );
}

export default function ValidationPanel({ onClose, report, validating, definition, catalog, onSelect, onFix }) {
  const diagnostics = report?.diagnostics || [];
  const errors = report?.counts?.errors ?? diagnostics.filter((d) => d.severity === 'error').length;
  const safeFixes = diagnostics.map((d) => (d.fixes || []).find((f) => f.safe)).filter(Boolean);
  const nodeLabel = (id) => {
    const n = definition?.nodes?.find((x) => x.id === id);
    const label = n && catalog?.byId?.[n.op]?.label;
    return label ? `${label} (${id})` : id;
  };
  const subtitle = validating ? 'checking…' : report?.valid ? 'No errors: ready to train' : `${plural(errors, 'error')} block training`;

  return (
    <ViewFrame
      panel
      onClose={onClose}
      title={`Problems ${diagnostics.length}`}
      subtitle={subtitle}
      actions={
        <Button
          size="small"
          variant="outlined"
          disabled={!safeFixes.length}
          title={safeFixes.length ? 'Apply every fix marked safe' : 'No fix is marked safe'}
          onClick={() => safeFixes.forEach((f) => onFix(f.op))}
        >
          Fix All Safe
        </Button>
      }
    >
      <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1 }}>
        {!report && (
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}><CircularProgress size={16} /><Typography variant="body2">Validating…</Typography></Box>
        )}
        {report && diagnostics.length === 0 && <Alert severity="success">No problems. Every edge has a checked shape.</Alert>}
        {GROUPS.map((g) => {
          const items = diagnostics.filter((d) => (d.severity || 'info') === g.severity);
          if (!items.length) return null;
          return (
            <Box key={g.severity} sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
              <Typography sx={{ fontSize: 11, fontWeight: 600, color: g.color, textTransform: 'uppercase', letterSpacing: 0.4, mt: 0.5 }}>
                {g.label} ({items.length})
              </Typography>
              {items.map((d, i) => (
                <Problem key={`${d.code}-${i}`} d={d} group={g} nodeLabel={nodeLabel} onFix={onFix} onSelect={onSelect} />
              ))}
            </Box>
          );
        })}
        {report && (
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1 }}>
            Checked as you edit: structure, parameters, shapes, dtypes, device support and memory.
          </Typography>
        )}
      </Box>
    </ViewFrame>
  );
}
