// A gallery card: a tinted header strip with an optional tag, then a title, a description and a meta line.
// Used for sample projects and template-like galleries.
import { Box, ButtonBase, Typography } from '@mui/material';

export default function MediaCard({ tint, tag, title, description, meta, disabled, selected, onClick, children }) {
  return (
    <ButtonBase
      onClick={onClick}
      disabled={disabled}
      sx={{
        display: 'flex', flexDirection: 'column', alignItems: 'stretch', textAlign: 'left', borderRadius: '12px',
        overflow: 'hidden', border: selected ? 2 : 1, borderColor: selected ? 'primary.main' : 'divider',
        bgcolor: 'background.paper', opacity: disabled ? 0.6 : 1,
      }}
    >
      <Box sx={{ height: 80, background: `linear-gradient(135deg, ${tint}, ${tint}B3)`, display: 'flex', alignItems: 'flex-end', p: 1, boxSizing: 'border-box', gap: 0.75, flexWrap: 'wrap' }}>
        {children}
        {tag && (
          <Box component="span" sx={{ fontSize: 10, fontWeight: 600, px: 0.9, py: 0.25, borderRadius: '4px', bgcolor: 'rgba(255,255,255,0.92)', color: '#1D1D1F' }}>
            {tag}
          </Box>
        )}
      </Box>
      <Box sx={{ p: 1.5, pt: 1.25, display: 'flex', flexDirection: 'column', gap: 0.4 }}>
        <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{title}</Typography>
        {description && <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.4 }}>{description}</Typography>}
        {meta && <Typography variant="caption" sx={{ pt: 0.5 }}>{meta}</Typography>}
      </Box>
    </ButtonBase>
  );
}
