// A confusion matrix as a heat map (rows: true class, columns: predicted), as counts or row percentages.
import { useState } from 'react';
import { Box, ToggleButton, ToggleButtonGroup, Tooltip, Typography } from '@mui/material';
import { alpha, useTheme } from '@mui/material/styles';

export default function ConfusionMatrix({ labels = [], matrix = [], showToggle = true }) {
  const theme = useTheme();
  const [mode, setMode] = useState('counts');
  const n = labels.length;
  if (!n) return <Typography variant="body2" color="text.secondary">No confusion matrix.</Typography>;
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
      {showToggle && (
        <ToggleButtonGroup size="small" exclusive value={mode} onChange={(_, v) => v && setMode(v)}
                           sx={{ alignSelf: 'flex-end', '& .MuiToggleButton-root': { py: 0.125, px: 1, fontSize: 11 } }}>
          <ToggleButton value="counts">Counts</ToggleButton>
          <ToggleButton value="rows">Row %</ToggleButton>
        </ToggleButtonGroup>
      )}
      <Box role="table" aria-label="Confusion matrix"
           sx={{ display: 'grid', gridTemplateColumns: `minmax(64px, auto) repeat(${n}, minmax(0, 1fr))`, gap: '2px', fontSize: 11 }}>
        <span />
        {labels.map((l) => (
          <Typography key={l} variant="caption" noWrap sx={{ textAlign: 'center', pb: 0.25 }} title={l}>{l}</Typography>
        ))}
        {matrix.map((row, i) => {
          const total = row.reduce((a, b) => a + b, 0) || 1;
          return [
            <Typography key={`h${labels[i]}`} variant="caption" noWrap sx={{ alignSelf: 'center', pr: 0.5 }} title={labels[i]}>
              {labels[i]}
            </Typography>,
            ...row.map((v, j) => {
              const share = v / total;
              const strong = share > 0.45;
              return (
                <Tooltip key={`${labels[i]}-${labels[j]}`} title={`true ${labels[i]}, predicted ${labels[j]}: ${v} (${Math.round(share * 100)}%)`}>
                  <Box sx={{
                    height: 30, display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: '4px',
                    bgcolor: v === 0 ? 'action.hover' : alpha(theme.palette.primary.main, 0.1 + 0.85 * share),
                    color: strong ? 'primary.contrastText' : 'text.primary', fontVariantNumeric: 'tabular-nums',
                  }}>
                    {mode === 'counts' ? v.toLocaleString() : `${Math.round(share * 100)}%`}
                  </Box>
                </Tooltip>
              );
            }),
          ];
        })}
      </Box>
      <Typography variant="caption">Rows: true class · columns: predicted.</Typography>
    </Box>
  );
}
