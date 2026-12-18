// The designs' small macOS switch: a 30×18 track (green when on, grey when off) with a white knob. `flat` drops the
// knob's shadow, as the data and training designs draw it.
import { Box, ButtonBase } from '@mui/material';

export default function ToggleSwitch({ checked, onChange, disabled = false, label, flat = false }) {
  return (
    <ButtonBase
      role="switch"
      aria-checked={Boolean(checked)}
      aria-label={label}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      sx={{ width: 30, height: 18, borderRadius: '9px', flex: '0 0 30px', position: 'relative', bgcolor: checked ? 'switchOn' : 'control', transition: 'background-color .15s' }}
    >
      <Box component="span" sx={{ position: 'absolute', left: checked ? 14 : 2, top: 2, width: 14, height: 14, borderRadius: '50%', bgcolor: 'common.white', boxShadow: flat ? 'none' : '0 1px 2px rgba(0,0,0,0.2)', transition: 'left .15s' }} />
    </ButtonBase>
  );
}
