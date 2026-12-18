// The Compare design's settings table: a grey head row, one row per setting with each run's value, and the first
// (reference) run's value tinted where the runs differ.
import { Box } from '@mui/material';

export default function SettingsDiff({ title, columns, rows }) {
  const grid = { display: 'grid', gridTemplateColumns: `1.6fr repeat(${columns.length}, 1fr)`, p: '8px 16px', lineHeight: 'normal' };
  return (
    <Box role="table" aria-label="Settings" sx={{ border: 1, borderColor: 'divider', borderRadius: '10px', overflow: 'hidden' }}>
      <Box role="row" sx={{ ...grid, fontSize: 11, fontWeight: 600, color: 'text.secondary', bgcolor: 'background.subtle', borderBottom: 1, borderColor: 'divider' }}>
        <span role="columnheader">{title}</span>
        {columns.map((c) => <span role="columnheader" key={c.key}>{c.label}</span>)}
      </Box>
      {rows.map((r) => (
        <Box role="row" key={r.key} sx={{ ...grid, fontSize: 12, borderBottom: 1, borderColor: 'background.rowLine' }}>
          <Box component="span" role="rowheader" sx={{ color: 'home.textStrong' }}>{r.label}</Box>
          {r.values.map((v, i) => (
            <Box component="span" role="cell" key={columns[i].key}
                 sx={i === 0 && r.differs ? { bgcolor: 'run.diffCell', mr: '12px', px: '6px', borderRadius: '4px' } : undefined}>
              {v}
            </Box>
          ))}
        </Box>
      ))}
    </Box>
  );
}
