// Vertical bars in SVG: a class balance (labelled bars with their values) or a histogram (touching bins with the
// range under the axis). Each bar has a tooltip.
import { useTheme } from '@mui/material';

const W = 600;

export default function DistributionBars({ bars, height = 190, labelled = false, range, ariaLabel }) {
  const theme = useTheme();
  const max = Math.max(1, ...bars.map((b) => b.value));
  const left = labelled ? 8 : 4;
  const bottom = labelled ? 30 : 18;
  const top = labelled ? 16 : 6;
  const slot = (W - left * 2) / Math.max(bars.length, 1);
  const width = labelled ? Math.min(64, slot * 0.6) : Math.max(slot - 2, 1);
  const base = height - bottom;
  const text = theme.palette.text.secondary;
  return (
    <svg viewBox={`0 0 ${W} ${height}`} width="100%" height={height} role="img" aria-label={ariaLabel} style={{ display: 'block' }}>
      <line x1={left} x2={W - left} y1={base} y2={base} stroke={theme.palette.divider} />
      {bars.map((b, i) => {
        const h = ((base - top) * b.value) / max;
        const cx = left + slot * i + slot / 2;
        return (
          <g key={b.key ?? b.label ?? i}>
            <rect x={cx - width / 2} y={base - h} width={width} height={h} rx={labelled ? 4 : 1} fill={theme.palette.primary.main}>
              <title>{b.tip}</title>
            </rect>
            {labelled && (
              <>
                <text x={cx} y={base - h - 5} textAnchor="middle" fontSize="11" fill={theme.palette.text.primary}>{b.value.toLocaleString()}</text>
                <text x={cx} y={base + 16} textAnchor="middle" fontSize="11" fill={text}>{b.label}</text>
              </>
            )}
          </g>
        );
      })}
      {range && (
        <>
          <text x={left} y={height - 4} fontSize="11" fill={text}>{range[0]}</text>
          <text x={W - left} y={height - 4} textAnchor="end" fontSize="11" fill={text}>{range[1]}</text>
        </>
      )}
    </svg>
  );
}
