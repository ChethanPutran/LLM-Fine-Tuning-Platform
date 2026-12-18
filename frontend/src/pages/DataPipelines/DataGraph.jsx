// The data pipeline's graph, read-only: step cards at their saved positions joined by curves, each with the rows it
// produced in the last preview or build (node_stats). Clicking a card selects the step.
import { Box, Typography } from '@mui/material';
import { categoryColor, CATEGORY_COLOR } from './categories';

const W = 150;
const MID = 38; // y of the ports, from the card's top

const settingsLine = (settings) => Object.values(settings || {})
  .filter((v) => ['string', 'number', 'boolean'].includes(typeof v))
  .slice(0, 3)
  .join(' · ');

const rowsText = (stats) => {
  if (!stats) return '';
  if (stats.outputs) return stats.outputs;
  return typeof stats.rows_out === 'number' ? `${stats.rows_out.toLocaleString()} rows` : '';
};

export default function DataGraph({ document, specs, stats, selectedId, onSelect }) {
  const nodes = document?.nodes || [];
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const specOf = (n) => specs.find((s) => s.id === n.step);
  const width = Math.max(600, ...nodes.map((n) => (n.position?.x || 0) + W + 40));
  const height = Math.max(380, ...nodes.map((n) => (n.position?.y || 0) + 140));
  const categories = [...new Set(specs.map((s) => s.category))];

  return (
    <Box sx={{
      position: 'relative', overflow: 'auto', minHeight: 420, borderRadius: '10px', border: 1, borderColor: 'divider',
      bgcolor: 'background.default', backgroundImage: (t) => `radial-gradient(${t.palette.divider} 1px, transparent 1px)`, backgroundSize: '18px 18px',
    }}
    >
      <Box sx={{ position: 'relative', width, height }}>
        <svg width={width} height={height} style={{ position: 'absolute', inset: 0 }} aria-hidden="true">
          {(document?.edges || []).map((e) => {
            const a = byId[e.source];
            const b = byId[e.target];
            if (!a || !b) return null;
            const x1 = (a.position?.x || 0) + W; const y1 = (a.position?.y || 0) + MID;
            const x2 = b.position?.x || 0; const y2 = (b.position?.y || 0) + MID;
            const m = (x1 + x2) / 2;
            return <path key={`${e.source}-${e.target}`} d={`M${x1} ${y1} C${m} ${y1} ${m} ${y2} ${x2} ${y2}`} fill="none" stroke="#AEAEB2" strokeWidth="1.6" />;
          })}
        </svg>
        {nodes.map((n) => {
          const spec = specOf(n);
          const s = stats?.[n.id];
          const selected = n.id === selectedId;
          return (
            <Box
              key={n.id}
              role="button"
              tabIndex={0}
              aria-pressed={selected}
              onClick={() => onSelect(n.id)}
              onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') onSelect(n.id); }}
              sx={{
                position: 'absolute', left: n.position?.x || 0, top: n.position?.y || 0, width: W, cursor: 'pointer',
                borderRadius: '10px', bgcolor: 'background.paper', overflow: 'hidden', fontSize: 12, boxShadow: 1,
                border: selected ? 2 : 1, borderColor: selected ? 'primary.main' : 'divider',
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75, px: 1.25, py: 0.75, borderBottom: 1, borderColor: 'divider' }}>
                <Box sx={{ width: 8, height: 8, borderRadius: '2px', bgcolor: categoryColor(spec?.category), flexShrink: 0 }} />
                <Typography sx={{ fontSize: 12, fontWeight: 600 }} noWrap>{n.title}</Typography>
              </Box>
              <Typography variant="caption" component="div" sx={{ px: 1.25, py: 0.5, lineHeight: 1.4 }} noWrap>
                {settingsLine(n.settings) || spec?.name || n.step}
              </Typography>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', px: 1.25, pb: 0.75, fontSize: 11 }}>
                <Typography variant="caption">{rowsText(s)}</Typography>
                {typeof s?.delta === 'number' && s.delta !== 0 && (
                  <Typography variant="caption" sx={{ color: s.delta > 0 ? 'success.main' : 'warning.main' }}>
                    {s.delta > 0 ? '+' : '−'}{Math.abs(s.delta).toLocaleString()}
                  </Typography>
                )}
              </Box>
            </Box>
          );
        })}
      </Box>
      <Box sx={{
        position: 'sticky', left: 14, bottom: 12, display: 'inline-flex', gap: 1.5, fontSize: 11, bgcolor: 'background.paper',
        px: 1.25, py: 0.6, borderRadius: '6px', border: 1, borderColor: 'divider', ml: 1.75, mb: 1.5,
      }}
      >
        {categories.map((c) => (
          <Box key={c} component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5, color: 'text.secondary' }}>
            <Box component="span" sx={{ width: 8, height: 8, borderRadius: '2px', bgcolor: CATEGORY_COLOR[c] || '#8E8E93' }} />
            {c.charAt(0).toUpperCase() + c.slice(1)}
          </Box>
        ))}
      </Box>
    </Box>
  );
}
