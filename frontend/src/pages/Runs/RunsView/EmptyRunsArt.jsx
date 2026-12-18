// The Runs empty state's picture (EmptyStates design): three dashed pipeline nodes with a play button in the middle.
import { useTheme } from '@mui/material/styles';

export default function EmptyRunsArt() {
  const { palette } = useTheme();
  const node = { width: 56, height: 40, rx: 9, fill: palette.background.subtle, stroke: palette.line.frame, strokeDasharray: '4 4' };
  return (
    <svg width="220" height="140" viewBox="0 0 220 140" role="img" aria-label="An empty pipeline: three dashed nodes waiting to be connected">
      <rect x="10" y="50" {...node} />
      <rect x="82" y="50" {...node} />
      <rect x="154" y="50" {...node} />
      <path d="M66 70h16M138 70h16" stroke={palette.line.frame} strokeWidth="2" strokeDasharray="3 3" />
      <circle cx="110" cy="70" r="16" fill={palette.primary.main} />
      <path d="M105 62l12 8-12 8z" fill={palette.primary.contrastText} />
      <circle cx="38" cy="30" r="4" fill={palette.background.tint} />
      <circle cx="182" cy="112" r="5" fill={palette.background.tint} />
      <circle cx="196" cy="26" r="3" fill={palette.graph.diffDot} />
    </svg>
  );
}
