// The data pipeline's graph, read-only: step cards at their saved positions on the dotted canvas, joined by curves,
// each with the backend's one-line summary and the rows it produced in the last preview or build (node_stats).
// Clicking a card selects the step. Sizes, colours and the legend are the DataPipeline design's.
import { Box, Typography } from '@mui/material';
import { alpha } from '@mui/material/styles';
import LegendItem from '../../components/ui/LegendItem.jsx';
import { categoryColor, CATEGORY_COLOR } from './categories';

const W = 140;
const MID = 38; // y of the ports, from the card's top

const rowsText = (stats) => {
  if (!stats) return '';
  if (stats.outputs) return stats.outputs;
  return typeof stats.rows_out === 'number' ? `${stats.rows_out.toLocaleString()} rows` : '';
};

const capitalise = (s) => s.charAt(0).toUpperCase() + s.slice(1);

function StepCard({ node, spec, stats, selected, onSelect }) {
  const delta = stats?.delta;
  return (
    <Box
      role="button"
      tabIndex={0}
      aria-pressed={selected}
      onClick={() => onSelect(node.id)}
      onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') onSelect(node.id); }}
      sx={{
        position: 'absolute', left: node.position?.x || 0, top: node.position?.y || 0, width: W, cursor: 'pointer',
        borderRadius: '10px', bgcolor: 'background.paper', overflow: 'hidden', fontSize: 12, lineHeight: 'normal',
        boxShadow: '0 1px 3px rgba(0,0,0,0.08)', border: selected ? '2px solid' : '1px solid',
        borderColor: selected ? 'primary.main' : 'control', boxSizing: 'content-box',
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: '6px', p: '7px 10px', borderBottom: 1, borderColor: 'graph.softLine' }}>
        <Box sx={{ width: 8, height: 8, borderRadius: '2px', bgcolor: categoryColor(spec?.category), flexShrink: 0 }} />
        <Box component="span" sx={{ fontWeight: 600 }}>{node.title}</Box>
      </Box>
      <Box sx={{ p: '6px 10px', color: 'text.secondary', lineHeight: 1.4 }}>{node.summary || spec?.name || node.step}</Box>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', p: '4px 10px 7px', fontSize: 11 }}>
        <Box component="span" sx={{ color: 'text.secondary' }}>{rowsText(stats)}</Box>
        {typeof delta === 'number' && delta !== 0 && (
          <Box component="span" sx={{ color: delta > 0 ? 'success.main' : 'warning.main' }}>
            {`${delta > 0 ? '+' : '−'}${Math.abs(delta).toLocaleString()}`}
          </Box>
        )}
      </Box>
    </Box>
  );
}

export default function DataGraph({ document, specs, stats, selectedId, onSelect }) {
  const nodes = document?.nodes || [];
  const byId = Object.fromEntries(nodes.map((n) => [n.id, n]));
  const specOf = (n) => specs.find((s) => s.id === n.step);
  const width = Math.max(...nodes.map((n) => (n.position?.x || 0) + W + 40), 0);
  const height = Math.max(...nodes.map((n) => (n.position?.y || 0) + 140), 0);
  const categories = [...new Set(specs.map((s) => s.category))];

  return (
    <Box sx={{
      flexGrow: 1, position: 'relative', minHeight: 470, overflow: 'hidden', bgcolor: 'background.canvas',
      backgroundImage: (t) => `radial-gradient(${t.palette.graph.diffDot} 1px, transparent 1px)`, backgroundSize: '18px 18px',
    }}
    >
      <Box sx={{ position: 'absolute', inset: 0, overflow: 'auto' }}>
        <Box sx={{ position: 'relative', width, height }}>
          <svg width={width} height={height} style={{ position: 'absolute', inset: 0 }} aria-hidden="true">
            {(document?.edges || []).map((e) => {
              const a = byId[e.source];
              const b = byId[e.target];
              if (!a || !b) return null;
              const x1 = (a.position?.x || 0) + W; const y1 = (a.position?.y || 0) + MID;
              const x2 = b.position?.x || 0; const y2 = (b.position?.y || 0) + MID;
              const m = (x1 + x2) / 2;
              return <Box component="path" key={`${e.source}-${e.target}`} d={`M${x1} ${y1} C${m} ${y1} ${m} ${y2} ${x2} ${y2}`} fill="none" sx={{ stroke: (t) => t.palette.home.faint }} strokeWidth="1.6" />;
            })}
          </svg>
          {nodes.map((n) => (
            <StepCard key={n.id} node={n} spec={specOf(n)} stats={stats?.[n.id]} selected={n.id === selectedId} onSelect={onSelect} />
          ))}
        </Box>
      </Box>
      {categories.length > 0 && (
        <Box sx={{
          position: 'absolute', left: 14, bottom: 12, display: 'flex', gap: '12px', fontSize: 11, lineHeight: 'normal',
          bgcolor: (t) => alpha(t.palette.background.paper, 0.9), p: '5px 10px', borderRadius: '6px', border: 1, borderColor: 'divider',
        }}
        >
          {categories.map((c) => (
            <LegendItem key={c} shape="square" dotSize={7} gap="5px" color={CATEGORY_COLOR[c] || '#8E8E93'} label={capitalise(c)} />
          ))}
        </Box>
      )}
    </Box>
  );
}
