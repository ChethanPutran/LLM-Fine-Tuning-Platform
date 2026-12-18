// Read-only code or text in a bordered monospace block that scrolls. With a title or step it gets a header with a copy
// button (a command in a how-to); without one it is a plain block (YAML, JSON, logs).
import { useState } from 'react';
import { Box, Button, Typography } from '@mui/material';
import { MONO_STACK } from '../Theme.jsx';

export default function CodeBlock({ code, children, title, step, aside, minHeight, maxHeight, sx }) {
  const [copied, setCopied] = useState(false);
  const text = code ?? children;
  const hasHeader = title !== undefined || step !== undefined;
  const copy = () => {
    navigator.clipboard?.writeText(typeof text === 'string' ? text : '');
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <Box sx={{ border: 1, borderColor: 'divider', borderRadius: '10px', overflow: 'hidden', display: 'flex', flexDirection: 'column', ...sx }}>
      {hasHeader && (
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
      )}
      <Box
        component="pre"
        sx={{
          m: 0, px: 1.5, py: 1.25, bgcolor: hasHeader ? 'action.hover' : 'background.paper', fontFamily: MONO_STACK,
          fontSize: hasHeader ? 11.5 : 12, lineHeight: 1.55, whiteSpace: 'pre', overflow: 'auto', flexGrow: 1,
          minHeight: minHeight ?? (hasHeader ? undefined : 120), maxHeight,
        }}
      >
        {text}
      </Box>
    </Box>
  );
}
