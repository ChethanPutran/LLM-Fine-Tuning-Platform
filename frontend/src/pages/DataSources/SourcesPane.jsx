// The left column: public hubs, then connected storage (connections and storage kinds not available yet).
import { Box, ButtonBase, Typography } from '@mui/material';
import SourceBadge from '../../components/ui/SourceBadge';
import StatusDot from '../../components/ui/StatusDot';

const NOTE = { coming_soon: 'coming soon', plugin: 'plugin' };
const ACCESS = { read_only: 'read only', read_write: 'read and write' };

const Section = ({ children }) => (
  <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', px: 1.25, pt: 1.5, pb: 0.5 }}>{children}</Typography>
);

export default function SourcesPane({ providers, connections, selected, onSelect }) {
  const hubs = providers.filter((p) => p.kind === 'hub');
  const storage = providers.filter((p) => p.kind === 'storage');
  const byId = Object.fromEntries(providers.map((p) => [p.id, p]));
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
      <Section>Public</Section>
      {hubs.map((p) => {
        const active = p.id === selected;
        const available = p.status === 'available';
        return (
          <ButtonBase
            key={p.id}
            disabled={!available}
            onClick={() => onSelect(p.id)}
            title={p.note || undefined}
            sx={{
              display: 'flex', gap: 1, alignItems: 'center', px: 1.25, py: 0.85, borderRadius: '7px', justifyContent: 'flex-start',
              bgcolor: active ? 'primary.main' : 'transparent', color: active ? 'primary.contrastText' : 'text.primary',
              opacity: available || p.status === 'plugin' ? 1 : 0.55, '&:hover': { bgcolor: active ? 'primary.main' : 'action.hover' },
            }}
          >
            <SourceBadge code={p.badge} colorKey={p.id} />
            <Typography sx={{ fontSize: 13, flexGrow: 1, textAlign: 'left' }} noWrap>{p.name}</Typography>
            {NOTE[p.status] && <Typography sx={{ fontSize: 11 }}>{NOTE[p.status]}</Typography>}
          </ButtonBase>
        );
      })}
      <Section>Connected storage</Section>
      {connections.map((c) => (
        <Box key={c.id} sx={{ px: 1.25, py: 0.75 }} title={c.detail || undefined}>
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
            <SourceBadge code={byId[c.provider_id]?.badge || c.provider_id.slice(0, 2)} colorKey={c.provider_id} />
            <Typography sx={{ fontSize: 13, fontFamily: 'ui-monospace, Menlo, monospace' }} noWrap>{c.uri}</Typography>
          </Box>
          <Box sx={{ pl: 3.75 }}>
            <StatusDot size="small" status={c.status === 'connected' ? 'healthy' : 'failed'}
                       label={c.status === 'connected' ? `Connected · ${ACCESS[c.access]}` : c.detail || 'Error'} />
          </Box>
        </Box>
      ))}
      {storage.filter((p) => p.status !== 'available').map((p) => (
        <Box key={p.id} sx={{ px: 1.25, py: 0.75, opacity: 0.55, display: 'flex', gap: 1, alignItems: 'center' }}>
          <SourceBadge code={p.badge} colorKey={p.id} />
          <Typography sx={{ fontSize: 13, flexGrow: 1 }} noWrap>{p.name}</Typography>
          <Typography sx={{ fontSize: 11 }}>{NOTE[p.status]}</Typography>
        </Box>
      ))}
      {!connections.length && <Typography variant="caption" color="text.secondary" sx={{ px: 1.25 }}>No storage connected.</Typography>}
    </Box>
  );
}
