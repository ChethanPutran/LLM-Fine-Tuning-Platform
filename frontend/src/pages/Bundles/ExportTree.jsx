// What goes into an export: each group and its items with a checkbox, a per-item option (e.g. full data or metadata
// only) and its size; notes on what is never included.
import { Box, Checkbox, MenuItem, TextField, Typography } from '@mui/material';
import { Lock } from '@mui/icons-material';
import { formatBytes } from '../../utils/format';

const rowSx = { display: 'flex', alignItems: 'center', gap: 1, minHeight: 34, borderBottom: 1, borderColor: 'divider', fontSize: 13 };

function SizeCell({ bytes }) {
  return <Typography variant="caption" color="text.secondary" sx={{ width: 76, textAlign: 'right', flexShrink: 0 }}>{formatBytes(bytes)}</Typography>;
}

export default function ExportTree({ groups, excluded, choice, onGroup, onItem }) {
  return (
    <Box>
      {groups.map((g) => {
        const on = choice.groups[g.kind];
        return (
          <Box key={g.kind}>
            <Box sx={rowSx}>
              <Checkbox size="small" checked={on} onChange={(e) => onGroup(g.kind, e.target.checked)} sx={{ p: 0.25 }}
                slotProps={{ input: { 'aria-label': g.label } }} />
              <Typography sx={{ flexGrow: 1, fontSize: 13, fontWeight: 600 }}>
                {g.label}{g.items.length ? ` (${g.items.length})` : ''}
              </Typography>
              <SizeCell bytes={g.size_bytes} />
            </Box>
            {g.items.map((item) => {
              const c = choice.items[item.key];
              return (
                <Box key={item.key} sx={{ ...rowSx, pl: 3, opacity: on ? 1 : 0.5 }}>
                  <Checkbox size="small" checked={on && c.included} disabled={!on} sx={{ p: 0.25 }}
                    onChange={(e) => onItem(item.key, { ...c, included: e.target.checked })}
                    slotProps={{ input: { 'aria-label': item.label } }} />
                  <Typography sx={{ flexGrow: 1, fontSize: 13 }} noWrap>{item.label}</Typography>
                  {item.options.length > 0 && (
                    <TextField select size="small" variant="standard" value={c.option || ''} disabled={!on || !c.included}
                      onChange={(e) => onItem(item.key, { ...c, option: e.target.value })}
                      slotProps={{ htmlInput: { 'aria-label': `What to include of ${item.label}` } }}
                      sx={{ '& .MuiInputBase-input': { fontSize: 12, color: 'primary.main' } }}>
                      {item.options.map((o) => <MenuItem key={o.id} value={o.id}>{o.label}</MenuItem>)}
                    </TextField>
                  )}
                  <SizeCell bytes={item.size_bytes} />
                </Box>
              );
            })}
          </Box>
        );
      })}
      {excluded.map((note) => (
        <Box key={note} sx={{ ...rowSx, color: 'text.disabled' }}>
          <Lock sx={{ fontSize: 16, mx: 0.5 }} />
          <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{note}</Typography>
        </Box>
      ))}
    </Box>
  );
}
