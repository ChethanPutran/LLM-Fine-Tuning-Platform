// Source lines with numbers and per-line highlights (selected node, custom-code regions), scrolled to `focusLine`.
import { useEffect, useRef } from 'react';
import { Box } from '@mui/material';

const TONES = { selected: 'primary.main', custom: 'warning.main' };

export default function CodeLines({ source, marks = {}, focusLine }) {
  const ref = useRef(null);
  useEffect(() => {
    if (!focusLine || !ref.current) return;
    ref.current.querySelector(`[data-line="${focusLine}"]`)?.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }, [focusLine, source]);
  return (
    <Box ref={ref} sx={{ fontFamily: 'monospace', fontSize: 12, lineHeight: '18px', py: 1, overflow: 'auto', height: '100%' }}>
      {String(source || '').split('\n').map((text, i) => {
        const n = i + 1;
        const tone = TONES[marks[n]];
        return (
          <Box
            key={n}
            data-line={n}
            sx={{
              display: 'flex', whiteSpace: 'pre', borderLeft: 3, borderColor: tone || 'transparent',
              bgcolor: tone ? (theme) => `color-mix(in srgb, ${theme.palette[marks[n] === 'custom' ? 'warning' : 'primary'].main} 12%, transparent)` : 'transparent',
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
