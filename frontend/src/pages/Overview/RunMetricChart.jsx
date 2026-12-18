// The headline metric of each run as a line over run numbers (the Overview's chart): light grid, the best run as a
// larger green dot, a tooltip on every point. Run numbers without the metric are gaps on the x axis.
import { Typography, useTheme } from '@mui/material';
import { formatMetric } from '../../utils/metricFormat';

const W = 560;
const H = 170;
const LEFT = 36;
const RIGHT = 550;
const BASE = 150;
const SPAN = 140;

export default function RunMetricChart({ points, bestRun, label }) {
  const theme = useTheme();
  if (!points?.length) return <Typography variant="body2" color="text.secondary">No runs with this metric yet.</Typography>;
  const values = points.map((p) => p.value);
  const lo = Math.floor(Math.min(...values) * 20 - 1) / 20;
  const hi = Math.ceil(Math.max(...values) * 20 + 0.5) / 20;
  const first = points[0].run_number;
  const last = points[points.length - 1].run_number;
  const x = (n) => LEFT + ((n - first) / Math.max(last - first, 1)) * (RIGHT - LEFT);
  const y = (v) => BASE - ((v - lo) / (hi - lo)) * SPAN;
  const grid = [];
  for (let g = Math.ceil(lo * 10) / 10; g <= hi + 1e-9; g = Math.round((g + 0.1) * 10) / 10) grid.push(g);
  const muted = theme.palette.text.secondary;
  return (
    <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: H }} role="img"
      aria-label={`${label || 'Metric'} across runs #${first} to #${last}`}>
      <line x1={LEFT} y1={BASE} x2={RIGHT} y2={BASE} stroke={theme.palette.control} />
      {grid.map((g) => (
        <g key={g}>
          <line x1={LEFT} y1={y(g)} x2={RIGHT} y2={y(g)} stroke={theme.palette.gridline} />
          <text x={30} y={y(g) + 3} textAnchor="end" fontSize="10" fill={muted}>{g.toFixed(1)}</text>
        </g>
      ))}
      <polyline points={points.map((p) => `${x(p.run_number).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ')}
        fill="none" stroke={theme.palette.primary.main} strokeWidth="2" strokeLinejoin="round" />
      {points.map((p) => {
        const best = p.run_number === bestRun;
        return (
          <circle key={p.run_number} cx={x(p.run_number)} cy={y(p.value)} r={best ? 6 : 4}
            fill={best ? theme.palette.success.main : theme.palette.primary.main} stroke={theme.palette.background.paper} strokeWidth="2">
            <title>{`Run #${p.run_number}: ${formatMetric(p.value)}`}</title>
          </circle>
        );
      })}
      <text x={LEFT} y={166} fontSize="10" fill={muted}>{`#${first}`}</text>
      <text x={RIGHT} y={166} textAnchor="end" fontSize="10" fill={muted}>{`#${last}`}</text>
    </svg>
  );
}
