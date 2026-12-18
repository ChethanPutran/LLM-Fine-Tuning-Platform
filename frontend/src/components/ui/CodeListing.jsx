// A read-only code listing with line numbers. `marks` highlights lines with a palette colour ({12: 'primary',
// 31: 'warning'}: a bar on the left and a light tint); the listing scrolls to `focusLine` when it changes.
import { useEffect, useRef } from 'react';
import { Box } from '@mui/material';

export default function CodeListing({ source, marks = {}, focusLine, sx }) {
  const ref = useRef(null);
  useEffect(() => {
    if (!focusLine || !ref.current) return;
    ref.current.querySelector(`[data-line="${focusLine}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [focusLine, source]);
  return (
    <Box ref={ref} sx={{ fontFamily: 'monospace', fontSize: 12, lineHeight: '18px', py: 1, overflow: 'auto', height: '100%', ...sx }}>
      {String(source || '').split('\n').map((text, i) => {
        const n = i + 1;
        const tone = marks[n];
        return (
          <Box
            key={n}
            data-line={n}
            sx={{
              display: 'flex', whiteSpace: 'pre', borderLeft: 3, borderColor: tone ? `${tone}.main` : 'transparent',
              bgcolor: tone ? (theme) => `color-mix(in srgb, ${theme.palette[tone].main} 12%, transparent)` : 'transparent',
            }}
          >
            <Box component="span" sx={{ width: 44, flex: '0 0 44px', textAlign: 'right', pr: 1.5, color: 'text.disabled', userSelect: 'none' }}>{n}</Box>
            <Box component="span">{text || ' '}</Box>
          </Box>
        );
      })}
    </Box>
  );
}
