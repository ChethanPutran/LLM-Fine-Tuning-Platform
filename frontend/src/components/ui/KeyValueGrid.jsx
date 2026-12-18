// Label / value pairs in two columns (a run record, a machine snapshot, an estimate).
import { Box, Typography } from '@mui/material';

export default function KeyValueGrid({ rows, labelWidth = 'auto', mono = false, sx }) {
  return (
    <Box sx={{ display: 'grid', gridTemplateColumns: `${labelWidth} minmax(0, 1fr)`, gap: '6px 14px', fontSize: 12, ...sx }}>
      {rows.filter(Boolean).map((row) => (
        <Box key={row.label} sx={{ display: 'contents' }}>
          <Typography component="span" sx={{ fontSize: 12, color: 'text.secondary' }}>{row.label}</Typography>
          <Typography
            component="span"
            title={typeof row.value === 'string' ? row.value : undefined}
            sx={{
              fontSize: 12, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
              fontFamily: row.mono ?? mono ? 'ui-monospace, SFMono-Regular, Menlo, monospace' : undefined,
            }}
          >
            {row.value}
          </Typography>
        </Box>
      ))}
    </Box>
  );
}
