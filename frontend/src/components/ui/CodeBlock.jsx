// A block of code or a shell command with a copy button, optionally titled and numbered (a step in a how-to).
import { useState } from 'react';
import { Box, Button, Typography } from '@mui/material';
import { MONO_STACK } from '../Theme.jsx';

export default function CodeBlock({ code, title, step, aside, sx }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard?.writeText(code || '');
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: '10px', overflow: 'hidden', display: 'flex', flexDirection: 'column', ...sx }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.5, py: 0.75, borderBottom: 1, borderColor: 'divider' }}>
        {step !== undefined && (
          <Box
            component="span"
            sx={{
              width: 18, height: 18, borderRadius: '50%', bgcolor: 'action.selected', color: 'primary.main', fontSize: 10,
              fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
            }}
          >
            {step}
          </Box>
        )}
        <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }} noWrap>{title}</Typography>
        {aside && <Typography variant="caption" color="text.secondary" noWrap>{aside}</Typography>}
        <Button size="small" variant="outlined" onClick={copy} sx={{ minWidth: 0, py: 0, px: 1, fontSize: 11 }}>
          {copied ? 'Copied' : 'Copy'}
        </Button>
      </Box>
      <Box
        component="pre"
        sx={{
          m: 0, px: 1.5, py: 1.25, bgcolor: 'action.hover', fontFamily: MONO_STACK, fontSize: 11.5, lineHeight: 1.55,
          whiteSpace: 'pre', overflowX: 'auto', flexGrow: 1,
        }}
      >
        {code}
      </Box>
    </Box>
  );
}
