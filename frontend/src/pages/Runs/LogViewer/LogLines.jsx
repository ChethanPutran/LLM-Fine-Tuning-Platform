// Log lines in a monospaced list: line number, local time, level and the message with search matches marked.
import { Box, Button, Typography } from '@mui/material';
import { alpha } from '@mui/material/styles';
import { utcDate } from '../time';

const LEVEL_TONE = { error: 'error', warning: 'warning' };

const time = (iso) => {
  const d = utcDate(iso);
  if (Number.isNaN(d.getTime())) return '';
  return `${d.toLocaleTimeString([], { hour12: false })}.${String(d.getMilliseconds()).padStart(3, '0')}`;
};

function Highlight({ text, query, current }) {
  if (!query) return text;
  const lower = text.toLowerCase();
  const q = query.toLowerCase();
  const parts = [];
  let at = 0;
  for (let i = lower.indexOf(q); i >= 0; i = lower.indexOf(q, i + q.length)) {
    parts.push(text.slice(at, i));
    parts.push(
      <Box component="mark" key={i} sx={{ bgcolor: current ? 'warning.main' : 'warning.light', color: 'common.black', borderRadius: '2px', px: '1px' }}>
        {text.slice(i, i + q.length)}
      </Box>,
    );
    at = i + q.length;
  }
  parts.push(text.slice(at));
  return parts;
}

export default function LogLines({ items, query, matches, currentLine, wrap, hasEarlier, onLoadEarlier, boxRef, showStep, stepName }) {
  return (
    <Box
      ref={boxRef}
      sx={{
        flexGrow: 1, minHeight: 0, overflow: 'auto', py: 1, bgcolor: 'background.default',
        fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace', fontSize: 11.5, lineHeight: 1.75,
      }}
    >
      {hasEarlier && (
        <Box sx={{ px: 2, pb: 0.5 }}>
          <Button size="small" onClick={onLoadEarlier}>Load earlier lines</Button>
        </Box>
      )}
      {items.length === 0 && (
        <Typography variant="body2" color="text.secondary" sx={{ px: 2, py: 1, fontFamily: 'inherit' }}>No log lines.</Typography>
      )}
      {items.map((l) => {
        const tone = LEVEL_TONE[l.level];
        const isCurrent = l.line === currentLine;
        const isMatch = matches.has(l.line);
        return (
          <Box
            key={l.line}
            id={`log-line-${l.line}`}
            sx={{
              display: 'flex', gap: 1.5, px: 2,
              bgcolor: (t) => (isCurrent ? t.palette.action.selected : tone ? alpha(t.palette[tone].main, 0.08) : 'transparent'),
            }}
          >
            <Box component="span" sx={{ width: 44, flex: '0 0 44px', textAlign: 'right', color: 'text.disabled' }}>{l.line}</Box>
            <Box component="span" sx={{ flex: '0 0 92px', color: 'text.secondary' }}>{time(l.timestamp)}</Box>
            <Box component="span" sx={{ flex: '0 0 60px' }}>
              <Box
                component="span"
                sx={{
                  fontSize: 10, fontWeight: 600, px: '5px', borderRadius: '3px', textTransform: 'uppercase',
                  bgcolor: tone ? `${tone}.main` : 'action.hover', color: tone ? `${tone}.contrastText` : 'text.secondary',
                }}
              >
                {l.level}
              </Box>
            </Box>
            {showStep && (
              <Box component="span" sx={{ flex: '0 0 110px', color: 'text.secondary', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {l.node_id ? stepName(l.node_id) : 'run'}
              </Box>
            )}
            <Box component="span" sx={{ minWidth: 0, color: 'text.primary', whiteSpace: wrap ? 'pre-wrap' : 'pre', wordBreak: wrap ? 'break-word' : 'normal', overflow: 'hidden', textOverflow: 'ellipsis' }}>
              {isMatch ? <Highlight text={l.message} query={query} current={isCurrent} /> : l.message}
            </Box>
          </Box>
        );
      })}
    </Box>
  );
}
