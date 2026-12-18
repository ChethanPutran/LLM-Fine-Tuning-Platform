// A selectable row card (radio): title, optional tag, a description line and a right-hand note.
import { Box, ButtonBase, Chip, Typography } from '@mui/material';

export default function ChoiceCard({ title, tag, tagColor = 'default', description, note, selected, disabled, onSelect }) {
  return (
    <ButtonBase
      role="radio"
      aria-checked={selected}
      disabled={disabled}
      onClick={onSelect}
      sx={{
        width: '100%', display: 'flex', gap: 1.5, alignItems: 'center', textAlign: 'left', px: 1.5, py: 1.25,
        borderRadius: '10px', border: selected ? 2 : 1, borderColor: selected ? 'primary.main' : 'divider',
        bgcolor: selected ? 'action.selected' : 'background.paper', opacity: disabled ? 0.55 : 1,
      }}
    >
      <Box aria-hidden sx={{ width: 16, height: 16, flex: '0 0 16px', borderRadius: '50%', boxSizing: 'border-box', border: selected ? 5 : 1.5, borderColor: selected ? 'primary.main' : 'text.disabled' }} />
      <Box sx={{ flexGrow: 1, minWidth: 0 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{title}</Typography>
          {tag && <Chip size="small" color={tagColor} variant={tagColor === 'default' ? 'filled' : 'outlined'} label={tag} />}
        </Box>
        {description && <Typography variant="caption" component="div">{description}</Typography>}
      </Box>
      {note && <Typography variant="caption" sx={{ whiteSpace: 'nowrap', textAlign: 'right' }}>{note}</Typography>}
    </ButtonBase>
  );
}
