// One hub search result: id, description, downloads, size, licence, how well it fits the project, and its action.
import { Box, Button, Paper, Typography } from '@mui/material';
import { formatBytes } from '../../utils/format';

const LEVEL_COLOR = { good: 'success.main', warning: 'warning.main', neutral: 'text.secondary' };
const LEVEL_MARK = { good: '●', warning: '▲', neutral: '●' };

const compact = (n) => (n >= 1000 ? `${(n / 1000).toFixed(1)}k` : String(n));

export default function ResultCard({ item, selected, onSelect, onImport, onOpen }) {
  return (
    <Paper
      variant="outlined"
      onClick={onSelect}
      sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 0.75, borderRadius: '10px', cursor: 'pointer', borderWidth: selected ? 2 : 1, borderColor: selected ? 'primary.main' : 'divider' }}
    >
      <Typography sx={{ fontSize: 12, fontWeight: 600, fontFamily: 'ui-monospace, Menlo, monospace' }} noWrap title={item.ref}>{item.ref}</Typography>
      <Typography sx={{ fontSize: 12, color: 'text.secondary', lineHeight: 1.4, flexGrow: 1 }}>{item.description}</Typography>
      <Box sx={{ display: 'flex', gap: 1.5, fontSize: 11, color: 'text.secondary' }}>
        <span>↓ {compact(item.downloads)}</span>
        <span>{formatBytes(item.size_bytes)}</span>
        {item.license && <span>{item.license}</span>}
      </Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Typography sx={{ fontSize: 11, color: LEVEL_COLOR[item.assessment.level], flexGrow: 1 }}>
          {LEVEL_MARK[item.assessment.level]} {item.assessment.text}
        </Typography>
        {item.imported ? (
          <Button size="small" variant="outlined" onClick={(e) => { e.stopPropagation(); onOpen(item.imported); }}>Open</Button>
        ) : (
          <Button size="small" variant={selected ? 'contained' : 'outlined'} onClick={(e) => { e.stopPropagation(); onImport(item); }}>Import…</Button>
        )}
      </Box>
    </Paper>
  );
}
