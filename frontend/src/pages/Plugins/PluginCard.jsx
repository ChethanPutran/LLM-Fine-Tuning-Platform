// One installed plugin: what it provides, where it came from, whether it fits this platform, and its on/off switch.
import { Box, Chip, Paper, Switch, Tooltip, Typography } from '@mui/material';
import InitialsAvatar from '../../components/ui/InitialsAvatar';

export default function PluginCard({ plugin, kindLabel, onToggle }) {
  const { compatible, enabled } = plugin;
  const pending = plugin.permissions.filter((p) => !p.approved);
  let tip = enabled ? 'Enabled' : 'Disabled';
  if (!compatible) tip = 'Cannot enable: incompatible';
  return (
    <Paper variant="outlined" sx={{ borderRadius: '10px', px: 1.75, py: 1.5, display: 'flex', alignItems: 'center', gap: 1.75, opacity: compatible ? 1 : 0.75 }}>
      <InitialsAvatar name={plugin.name} id={plugin.id} size={36} variant="rounded" muted={!compatible} />
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.4, flexGrow: 1, minWidth: 0 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{plugin.name}</Typography>
          <Typography variant="caption" color="text.secondary">{plugin.version}</Typography>
          {plugin.kinds.map((k) => <Chip key={k} size="small" label={kindLabel(k)} sx={{ height: 18, fontSize: 10 }} />)}
        </Box>
        <Typography sx={{ fontSize: 12, color: 'text.secondary' }}>{plugin.description}</Typography>
        <Typography sx={{ fontSize: 11, color: 'text.secondary', fontFamily: 'monospace' }}>{plugin.source.type}: {plugin.source.ref}</Typography>
        {pending.length > 0 && (
          <Typography variant="caption" color="warning.main">
            Asks for: {pending.map((p) => `${p.id} (${p.detail})`).join(', ')}
          </Typography>
        )}
      </Box>
      <Typography sx={{ fontSize: 12, width: 170, flexShrink: 0, color: compatible ? 'success.main' : 'error.main' }}>
        {compatible ? '✓ Compatible' : `✕ Incompatible${plugin.compatibility_message ? `: ${plugin.compatibility_message}` : ''}`}
      </Typography>
      <Tooltip title={tip}>
        <span>
          <Switch
            size="small" checked={enabled} disabled={!compatible}
            slotProps={{ input: { 'aria-label': `Enable ${plugin.name}` } }}
            onChange={(e) => onToggle(plugin, e.target.checked)}
          />
        </span>
      </Tooltip>
    </Paper>
  );
}
