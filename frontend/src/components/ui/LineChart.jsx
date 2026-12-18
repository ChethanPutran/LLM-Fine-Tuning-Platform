// A simple time-series chart in SVG: thin lines, a legend for two or more series, gridlines, and a <title> tooltip
// on each line. `series` = [{ key, label, points: [{ t, value }] }]; values share one y scale from 0 to `yMax`.
import { Box, Typography, useTheme } from '@mui/material';

const W = 420;
const H = 170;
const LEFT = 34;
const RIGHT = 410;
const BOTTOM = 146;
const TOP = 10;

/** The theme colour of series number `i`, the same in the legend and the chart. */
const seriesColor = (theme, i) => {
  const p = theme.palette;
  return [p.primary.main, p.warning.main, p.secondary.main, p.success.main, p.error.main, p.info.main][i % 6];
};

const timeLabel = (ms, spanMs) => {
  const d = new Date(ms);
  return spanMs > 2 * 86400000
    ? d.toLocaleDateString(undefined, { weekday: 'short' })
    : d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
};

export default function LineChart({ series, yMax = 100, unit = '%', ariaLabel, ticks = 5 }) {
  const theme = useTheme();
  const times = series.flatMap((s) => s.points.map((p) => new Date(p.t).getTime())).filter((t) => !Number.isNaN(t));
  if (!times.length) {
    return <Typography variant="body2" color="text.secondary">No samples yet.</Typography>;
  }
  const t0 = Math.min(...times);
  const t1 = Math.max(...times);
  const span = Math.max(t1 - t0, 1);
  const x = (t) => LEFT + ((t - t0) / span) * (RIGHT - LEFT);
  const y = (v) => BOTTOM - (Math.max(0, Math.min(v, yMax)) / yMax) * (BOTTOM - TOP);
  const grid = [yMax / 2, yMax];
  const xTicks = Array.from({ length: ticks }, (_, i) => t0 + (span * i) / (ticks - 1));
  const muted = theme.palette.text.secondary;

  return (
    <Box>
      {series.length > 1 && (
        <Box sx={{ display: 'flex', gap: 1.5, flexWrap: 'wrap', justifyContent: 'flex-end', mb: 0.5 }}>
          {series.map((s, i) => (
            <Box key={s.key} component="span" sx={{ display: 'inline-flex', alignItems: 'center', gap: 0.5, fontSize: 11 }}>
              <Box component="span" sx={{ width: 7, height: 7, borderRadius: '50%', bgcolor: seriesColor(theme, i) }} />
              {s.label}
            </Box>
          ))}
        </Box>
      )}
      <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 'auto', display: 'block' }} role="img" aria-label={ariaLabel}>
        <line x1={LEFT} y1={BOTTOM} x2={RIGHT} y2={BOTTOM} stroke={theme.palette.divider} />
        {grid.map((g) => (
          <g key={g}>
            <line x1={LEFT} y1={y(g)} x2={RIGHT} y2={y(g)} stroke={theme.palette.divider} strokeDasharray="2 3" />
            <text x={LEFT - 6} y={y(g) + 3} textAnchor="end" fontSize="7.5" fill={muted}>{`${g}${unit}`}</text>
          </g>
        ))}
        {series.map((s, i) => (
          <polyline
            key={s.key}
            fill="none"
            stroke={seriesColor(theme, i)}
            strokeWidth="1.5"
            strokeLinejoin="round"
            points={s.points.map((p) => `${x(new Date(p.t).getTime()).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ')}
          >
            <title>{s.label}</title>
          </polyline>
        ))}
        {xTicks.map((t, i) => (
          <text key={t} x={x(t)} y={H - 8} textAnchor={i === 0 ? 'start' : i === ticks - 1 ? 'end' : 'middle'} fontSize="7.5" fill={muted}>
            {timeLabel(t, span)}
          </text>
        ))}
      </svg>
    </Box>
  );
}
