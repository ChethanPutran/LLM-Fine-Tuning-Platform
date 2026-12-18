// The automations of the project as a source list: an enable switch, the name and the backend's status line.
import { Box, Button, ButtonBase, Switch, Typography } from '@mui/material';
import { Add as AddIcon } from '@mui/icons-material';
import { Panel, StatusDot } from '../../components/ui';

// AutomationSummary.status as a run status for the dot's tone (presentation only).
const STATUS_TONE = { ok: 'completed', failed: 'failed', fired: 'paused', paused: 'pending', never_run: 'pending' };

export default function AutomationList({ automations, selectedId, onSelect, onToggle, onNew }) {
  return (
    <Panel
      title="Automations"
      actions={<Button size="small" variant="outlined" startIcon={<AddIcon />} onClick={onNew}>New</Button>}
      bodySx={{ px: 1, pb: 1 }}
    >
      {automations.length === 0 && (
        <Typography variant="body2" color="text.secondary" sx={{ px: 1, py: 1 }}>No automations yet.</Typography>
      )}
      {automations.map((a) => {
        const selected = a.id === selectedId;
        return (
          <ButtonBase
            key={a.id}
            component="div"
            onClick={() => onSelect(a.id)}
            aria-current={selected ? 'true' : undefined}
            sx={{
              width: '100%', display: 'flex', alignItems: 'flex-start', gap: 1, p: 1, mb: 0.5, borderRadius: '8px',
              textAlign: 'left', bgcolor: selected ? 'action.selected' : 'transparent', '&:hover': { bgcolor: 'action.hover' },
            }}
          >
            <Switch
              size="small"
              checked={a.enabled}
              onClick={(e) => e.stopPropagation()}
              onChange={(e) => onToggle(a, e.target.checked)}
              slotProps={{ input: { 'aria-label': `${a.enabled ? 'Pause' : 'Enable'} ${a.name}` } }}
              sx={{ mt: -0.5, ml: -0.75 }}
            />
            <Box sx={{ minWidth: 0 }}>
              <Typography sx={{ fontSize: 12, fontWeight: 600, lineHeight: 1.35 }}>{a.name}</Typography>
              <StatusDot size="small" status={STATUS_TONE[a.status] || a.status} label={a.status_text} sx={{ color: 'text.secondary', whiteSpace: 'normal' }} />
            </Box>
          </ButtonBase>
        );
      })}
    </Panel>
  );
}
