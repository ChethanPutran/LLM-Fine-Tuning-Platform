// A dataset's versions in order (oldest to newest) with what changed in the selected one against its parent.
import { Box, Typography } from '@mui/material';
import { ArrowForward } from '@mui/icons-material';

const day = (iso) => new Date(iso).toLocaleDateString([], { day: 'numeric', month: 'short' });

export function DiffSummary({ diff }) {
  if (!diff) return null;
  return (
    <Box sx={{ display: 'flex', gap: 1.75, flexWrap: 'wrap', fontSize: 12 }}>
      <Typography component="span" sx={{ fontSize: 12, color: 'success.main' }}>+{diff.rows_added.toLocaleString()} rows</Typography>
      <Typography component="span" sx={{ fontSize: 12, color: 'error.main' }}>−{diff.rows_removed.toLocaleString()} rows</Typography>
      {diff.rows_changed > 0 && <Typography component="span" sx={{ fontSize: 12 }}>{diff.rows_changed.toLocaleString()} changed</Typography>}
      {diff.schema_changes.map((c) => (
        <Typography key={`${c.change}-${c.column}`} component="span" sx={{ fontSize: 12, color: 'warning.main' }}>
          schema: {c.change === 'removed' ? '−' : c.change === 'added' ? '+' : '~'} {c.column} ({c.type})
        </Typography>
      ))}
      <Typography component="span" sx={{ fontSize: 12, color: 'text.secondary' }}>{diff.from_version} → {diff.to_version}</Typography>
    </Box>
  );
}

export default function VersionStrip({ versions, selected, diff, unit }) {
  const ordered = [...versions].reverse();
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25, flexWrap: 'wrap' }}>
      {ordered.map((v, i) => (
        <Box key={v.version} sx={{ display: 'flex', alignItems: 'center', gap: 1.25 }}>
          <Box sx={{ px: 1.5, py: 1, borderRadius: '8px', border: v.version === selected ? 2 : 1, borderColor: v.version === selected ? 'primary.main' : 'divider', minWidth: 150 }}>
            <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{v.version} · {day(v.created_at)}</Typography>
            <Typography variant="caption" color="text.secondary">{v.item_count.toLocaleString()} {unit} · {v.note}</Typography>
          </Box>
          {i < ordered.length - 1 && <ArrowForward sx={{ fontSize: 14, color: 'text.disabled' }} />}
        </Box>
      ))}
      <Box sx={{ flexGrow: 1 }} />
      <DiffSummary diff={diff} />
    </Box>
  );
}
