// The toolbar's filled search field (design: 28 px high, grey fill, magnifier, 220 px wide).
import { Box, InputBase } from '@mui/material';
import DesignIcon from './DesignIcon';

export default function ToolbarSearch({ value, onChange, placeholder, ariaLabel, width = 220 }) {
  return (
    <Box component="label" sx={{
      display: 'flex', alignItems: 'center', gap: '6px', height: 28, px: '10px', bgcolor: 'background.note',
      borderRadius: '7px', width, boxSizing: 'border-box', color: 'text.secondary',
    }}>
      <DesignIcon name="search" size={13} strokeWidth={2} />
      <InputBase
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        inputProps={{ 'aria-label': ariaLabel || placeholder }}
        sx={{ flexGrow: 1, fontSize: 13, '& input': { p: 0, '&::placeholder': { color: 'text.secondary', opacity: 1 } } }}
      />
    </Box>
  );
}
