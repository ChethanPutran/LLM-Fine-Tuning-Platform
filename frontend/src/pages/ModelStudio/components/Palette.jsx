// Component palette (d10 §4): categories and components come from GET /model-studio/components.
import { useMemo, useState } from 'react';
import {
  Accordion,
  AccordionDetails,
  AccordionSummary,
  Box,
  Button,
  Divider,
  InputAdornment,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import { ExpandMore, Search, Input as InputIcon, Output as OutputIcon } from '@mui/icons-material';
import { DRAG_TYPE } from '../constants.js';


const Palette = ({ catalog, onAdd, onAddPort }) => {
  const [query, setQuery] = useState('');
  const [open, setOpen] = useState({ mlp: true });

  const grouped = useMemo(() => {
    const q = query.trim().toLowerCase();
    const match = (c) =>
      !q || c.label.toLowerCase().includes(q) || c.summary.toLowerCase().includes(q) || c.id.toLowerCase().includes(q);
    return catalog.categories
      .map((cat) => ({ ...cat, items: catalog.components.filter((c) => c.category === cat.id && match(c)) }))
      .filter((cat) => cat.items.length > 0);
  }, [catalog, query]);

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column', minHeight: 0 }}>
      <Box sx={{ p: 1 }}>
        <TextField
          size="small"
          fullWidth
          placeholder="Search components"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <Search fontSize="small" />
                </InputAdornment>
              ),
            },
          }}
        />
        <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
          <Button size="small" variant="outlined" startIcon={<InputIcon />} onClick={() => onAddPort('$in')} fullWidth>
            Input
          </Button>
          <Button size="small" variant="outlined" startIcon={<OutputIcon />} onClick={() => onAddPort('$out')} fullWidth>
            Output
          </Button>
        </Box>
      </Box>
      <Divider />
      <Box sx={{ overflowY: 'auto', flex: 1 }}>
        {grouped.map((cat) => (
          <Accordion
            key={cat.id}
            disableGutters
            elevation={0}
            expanded={Boolean(query.trim()) || Boolean(open[cat.id])}
            onChange={(_, isOpen) => setOpen((o) => ({ ...o, [cat.id]: isOpen }))}
          >
            <AccordionSummary expandIcon={<ExpandMore />} sx={{ minHeight: 36, '& .MuiAccordionSummary-content': { my: 0.5 } }}>
              <Typography variant="body2" sx={{ fontWeight: 600 }}>
                {cat.label}{' '}
                <Typography component="span" variant="caption" sx={{ color: 'text.secondary' }}>
                  {cat.items.length}
                </Typography>
              </Typography>
            </AccordionSummary>
            <AccordionDetails sx={{ p: 0.5, pt: 0 }}>
              {cat.items.map((c) => (
                <Tooltip key={c.id} title={c.summary} placement="right">
                  <Box
                    draggable
                    onDragStart={(e) => {
                      e.dataTransfer.setData(DRAG_TYPE, c.id);
                      e.dataTransfer.effectAllowed = 'move';
                    }}
                    onDoubleClick={() => onAdd(c.id)}
                    sx={{
                      px: 1,
                      py: 0.5,
                      mb: 0.5,
                      borderRadius: 1,
                      cursor: 'grab',
                      borderLeft: 4,
                      borderColor: c.ui?.color || 'divider',
                      bgcolor: 'action.hover',
                      '&:hover': { bgcolor: 'action.selected' },
                    }}
                  >
                    <Typography variant="body2">{c.label}</Typography>
                  </Box>
                </Tooltip>
              ))}
            </AccordionDetails>
          </Accordion>
        ))}
        {grouped.length === 0 && (
          <Typography variant="body2" sx={{ p: 2, color: 'text.secondary' }}>
            No component matches “{query}”.
          </Typography>
        )}
      </Box>
      <Typography variant="caption" sx={{ p: 1, color: 'text.secondary' }}>
        Drag onto the canvas or double-click to add.
      </Typography>
    </Box>
  );
};

export default Palette;
