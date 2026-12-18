// The toolbar's filled search field (design: 28 px high, grey fill, magnifier, 220 px wide). look="field" is the
// designs' outlined .inp instead (white, 1 px frame line, 5 px corners, 12 px text); `end` goes after the text (a match
// count, arrows); `onKeyDown` gets the input's keys.
import { Box, InputBase } from '@mui/material';
import DesignIcon from './DesignIcon';

export default function ToolbarSearch({ value, onChange, placeholder, ariaLabel, width = 220, look, end = null, onKeyDown }) {
  const field = look === 'field';
  return (
    <Box component="label" sx={{
      display: 'flex', alignItems: 'center', gap: '6px', height: 28, px: field ? '9px' : '10px', bgcolor: field ? 'background.paper' : 'background.note',
      borderRadius: field ? '5px' : '7px', width, boxSizing: 'border-box', color: 'text.secondary',
      ...(field && { border: 1, borderColor: 'line.frame' }),
    }}>
      <DesignIcon name="search" size={13} strokeWidth={2} />
      <InputBase
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={onKeyDown}
        placeholder={placeholder}
        inputProps={{ 'aria-label': ariaLabel || placeholder }}
        sx={{ flexGrow: 1, minWidth: 0, fontSize: field ? 12 : 13, color: 'text.primary', '& input': { p: 0, '&::placeholder': { color: 'text.secondary', opacity: 1 } } }}
      />
      {end}
    </Box>
  );
}
