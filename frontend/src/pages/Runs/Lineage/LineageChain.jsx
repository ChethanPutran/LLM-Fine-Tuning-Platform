// A lineage chain as cards joined by arrows (newest on the left); a card opens what it stands for.
import { Box, ButtonBase, Typography } from '@mui/material';
import { ArrowBack } from '@mui/icons-material';

const KIND_COLOR = {
  endpoint: '#28A745', model: '#007AFF', model_path: '#007AFF', run: '#E07A00', dataset: '#8E44AD',
  output_path: '#8E44AD', model_graph: '#636366', checkpoint: '#20A0E0',
};
const KIND_LABEL = { model_path: 'model', output_path: 'data', endpoint: 'deployment', model_graph: 'model graph' };

export default function LineageChain({ items, onOpen }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'stretch', overflowX: 'auto', pb: 0.5 }}>
      {items.map((n, i) => (
        <Box key={n.key} sx={{ display: 'flex', alignItems: 'stretch', flex: '1 1 0', minWidth: 150 }}>
          <ButtonBase
            onClick={() => onOpen(n)}
            sx={{
              flex: 1, minWidth: 0, flexDirection: 'column', alignItems: 'flex-start', gap: 0.4, p: 1.1, borderRadius: '10px', textAlign: 'left',
              border: n.selected ? 2 : 1, borderColor: n.selected ? 'primary.main' : 'divider', bgcolor: 'background.paper',
            }}
          >
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
              <Box sx={{ width: 8, height: 8, borderRadius: '2px', bgcolor: KIND_COLOR[n.kind] || 'text.disabled' }} />
              <Typography variant="caption" color="text.secondary">{KIND_LABEL[n.kind] || n.kind.replace(/_/g, ' ')}</Typography>
            </Box>
            <Typography noWrap sx={{ fontSize: 12, fontWeight: 600, maxWidth: '100%' }} title={n.label}>{n.label}</Typography>
            <Typography noWrap variant="caption" color="text.secondary" sx={{ maxWidth: '100%' }} title={n.sub}>{n.sub}</Typography>
          </ButtonBase>
          {i < items.length - 1 && (
            <Box sx={{ flex: '0 0 26px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'text.disabled' }}>
              <ArrowBack sx={{ fontSize: 14 }} />
            </Box>
          )}
        </Box>
      ))}
    </Box>
  );
}
