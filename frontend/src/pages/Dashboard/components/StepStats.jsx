// The `stats` a step reported (e.g. preprocessing's stats.json: documents kept, duplicates removed, chunks),
// shown as a small two-column table under the step, collapsed by default.

import React, { useState } from 'react';
import { Box, Button, Typography } from '@mui/material';

const label = (key) => key.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());

const value = (v) => {
  if (v && typeof v === 'object') {
    return Object.entries(v).map(([k, n]) => `${k}: ${typeof n === 'number' ? n.toLocaleString() : n}`).join(', ') || '-';
  }
  return typeof v === 'number' ? v.toLocaleString() : String(v);
};

export const StepStats = ({ stats }) => {
  const [open, setOpen] = useState(false);
  const entries = Object.entries(stats || {});
  if (entries.length === 0) return null;
  return (
    <Box sx={{ mt: 0.5 }}>
      <Button size="small" onClick={() => setOpen(!open)} sx={{ px: 0, minWidth: 0 }}>
        {open ? 'Hide details' : `Details (${entries.length})`}
      </Button>
      {open && (
        <Box component="table" sx={{ fontSize: 12, borderCollapse: 'collapse',
          '& td': { py: 0.25, pr: 2, verticalAlign: 'top' } }}>
          <tbody>
            {entries.map(([k, v]) => (
              <tr key={k}>
                <td><Typography variant="caption" color="text.secondary">{label(k)}</Typography></td>
                <td><Typography variant="caption">{value(v)}</Typography></td>
              </tr>
            ))}
          </tbody>
        </Box>
      )}
    </Box>
  );
};
