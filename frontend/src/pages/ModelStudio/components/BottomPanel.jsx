// The Problems strip under the canvas (Studio design): the counts, one line per problem with its first fix, and the
// result of the last dry run (d09 §11.3, §13).
import { Box, Link, Typography } from '@mui/material';
import { formatBytes } from '../../../utils/format';
import { plural } from './views/viewUtils.js';

const MARK = { error: { c: 'error.main', t: '✕' }, warning: { c: 'warning.main', t: '!' }, info: { c: 'info.main', t: 'i' } };

const dryRunLine = (dryRun, report) => {
  const { result, running } = dryRun;
  if (running) return 'Dry run on the meta device…';
  if (!result) return null;
  if (!result.ok) return `Dry run failed: ${result.error || 'output shapes differ from the static check'}.`;
  const s = report?.summary;
  const memory = s?.training_bytes_estimate != null ? ` · peak training memory ${formatBytes(s.training_bytes_estimate)}${s.batch_example ? ` at batch ${s.batch_example}` : ''}` : '';
  return `Dry run on the ${result.device || 'meta'} device passed${memory}.`;
};

const BottomPanel = ({ report, validating, dryRun, onSelect, onFix, onOpen }) => {
  const errors = report?.counts?.errors || 0;
  const warnings = report?.counts?.warnings || 0;
  const items = report?.diagnostics || [];
  const line = dryRunLine(dryRun, report);
  return (
    <Box sx={{ height: 120, flexShrink: 0, borderTop: 1, borderColor: 'divider', display: 'flex', flexDirection: 'column', fontSize: 12, bgcolor: 'background.paper' }}>
      <Box sx={{ display: 'flex', gap: '14px', p: '6px 14px', borderBottom: 1, borderColor: 'graph.softLine' }}>
        <Box component="span" onClick={onOpen} title="Show the problems with their fixes" sx={{ color: 'text.secondary', cursor: 'pointer' }}>Problems</Box>
        <Box component="span" sx={{ fontWeight: 600 }}>
          {report ? `${plural(errors, 'error')} · ${plural(warnings, 'warning')}` : 'checking…'}
          {report && validating ? ' (re-checking…)' : ''}
        </Box>
      </Box>
      <Box sx={{ p: '8px 14px', display: 'flex', flexDirection: 'column', gap: '6px', overflowY: 'auto', minHeight: 0 }}>
        {items.map((d, i) => {
          const mark = MARK[d.severity] || MARK.info;
          const fix = d.fixes?.[0];
          return (
            <Box key={`${d.code}-${i}`} sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
              <Box component="span" aria-hidden="true" sx={{ color: mark.c, fontWeight: 700 }}>{mark.t}</Box>
              <Box
                component="span"
                onClick={() => d.node && onSelect(d.node)}
                sx={{ cursor: d.node ? 'pointer' : 'default' }}
                title={d.node ? `${d.code} · show ${d.node}` : d.code}
              >
                {d.message}
              </Box>
              {fix && (
                <Link component="button" onClick={() => onFix(fix.op)} sx={{ ml: 'auto', fontSize: 12, flexShrink: 0, color: 'primary.dark' }}>
                  {fix.label}
                </Link>
              )}
            </Box>
          );
        })}
        {line && <Typography component="div" sx={{ fontSize: 12, color: 'text.secondary' }}>{line}</Typography>}
      </Box>
    </Box>
  );
};

export default BottomPanel;
