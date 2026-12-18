// A simple vertical bar chart in SVG, one bar per series in each category, with a <title> tooltip per bar.
// categories: [label]; series: [{ label, color (theme path), values: [number], display?: [string] }].
import { Box, Typography } from '@mui/material';
import { useTheme } from '@mui/material/styles';

const W = 420;
const H = 190;
const BOTTOM = 22;
const TOP = 16;

const paletteColor = (theme, path) => path.split('.').reduce((o, k) => o?.[k], theme.palette) || path;

export default function BarChart({ categories = [], series = [], ariaLabel, showValues = true, height = H }) {
  const theme = useTheme();
  const max = Math.max(0, ...series.flatMap((s) => s.values || []));
  if (!categories.length || !max) return <Typography variant="body2" color="text.secondary">Nothing to show yet.</Typography>;
  const slot = (W - 20) / categories.length;
  const barW = Math.min(44, (slot * 0.7) / series.length);
  const h = (v) => (v / max) * (H - BOTTOM - TOP);
  const muted = theme.palette.text.secondary;
  return (
    <Box component="svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={ariaLabel} sx={{ width: '100%', height }}>
      <line x1="10" y1={H - BOTTOM} x2={W - 10} y2={H - BOTTOM} stroke={theme.palette.divider} />
      {categories.map((c, i) => {
        const cx = 10 + slot * (i + 0.5);
        const start = cx - (barW * series.length + 2 * (series.length - 1)) / 2;
        return (
          <g key={c}>
            {series.map((s, k) => {
              const v = s.values[i] || 0;
              const bx = start + k * (barW + 2);
              const label = s.display?.[i] ?? v.toLocaleString();
              return (
                <g key={s.label}>
                  <rect x={bx} y={H - BOTTOM - h(v)} width={barW} height={h(v)} rx="3" fill={paletteColor(theme, s.color)}>
                    <title>{`${c}${series.length > 1 ? `, ${s.label}` : ''}: ${label}`}</title>
                  </rect>
                  {showValues && series.length === 1 && (
                    <text x={bx + barW / 2} y={H - BOTTOM - h(v) - 4} textAnchor="middle" fontSize="10" fill={theme.palette.text.primary}>{label}</text>
                  )}
                </g>
              );
            })}
            <text x={cx} y={H - 6} textAnchor="middle" fontSize="10" fill={muted}>{c}</text>
          </g>
        );
      })}
    </Box>
  );
}
