// A horizontal step indicator for a wizard: numbered circles joined by lines, done steps checked.
import { Box, Typography } from '@mui/material';
import StepNumber from './StepNumber.jsx';

/** `steps`: labels; `active`: index of the current step. */
export default function Stepper({ steps, active }) {
  return (
    <Box component="ol" aria-label="Steps" sx={{ display: 'flex', alignItems: 'center', gap: 0.75, m: 0, p: 0, listStyle: 'none' }}>
      {steps.map((label, i) => {
        const state = i < active ? 'done' : i === active ? 'current' : 'todo';
        return (
          <Box component="li" key={label} aria-current={i === active ? 'step' : undefined} sx={{ display: 'flex', alignItems: 'center', gap: 0.75, flex: '1 1 0', minWidth: 0 }}>
            <StepNumber n={i + 1} state={state} size={22} />
            <Typography noWrap sx={{ fontSize: 12, fontWeight: i === active ? 700 : 400, color: i > active ? 'text.secondary' : 'text.primary' }}>{label}</Typography>
            {i < steps.length - 1 && <Box sx={{ flexGrow: 1, height: '1px', minWidth: 8, bgcolor: i < active ? 'success.main' : 'divider' }} />}
          </Box>
        );
      })}
    </Box>
  );
}
