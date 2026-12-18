// Settings as a preferences window: the configuration that takes effect, from GET /settings/catalog. A source list of
// sections on the left, the section's groups on the right; the section is in the URL (?section=storage). Values are
// set in backend/.env, so this screen shows them read-only with the variable that sets each.
import { useCallback, useEffect, useState } from 'react';
import { Alert, Box, IconButton, LinearProgress, List, Paper, Tooltip, Typography } from '@mui/material';
import {
  Cloud, DataObject, Memory, Refresh, Security, Settings as SettingsIcon, Storage,
} from '@mui/icons-material';
import { useSearchParams } from 'react-router-dom';
import { apiService } from '../../services/api';
import { SourceListRow, ToolbarActions } from '../../components/ui';
import { SettingCard } from './components/SettingCard';

// Pictures for the icon keys the catalog names.
const SECTION_ICONS = {
  general: SettingsIcon, execution: Memory, storage: Storage, data: DataObject, security: Security, deployment: Cloud,
};

const errText = (err) => (typeof err?.detail === 'string' ? err.detail : err?.message || 'Request failed');

const empty = (value) => value === null || value === undefined || value === '' || (Array.isArray(value) && !value.length);

const displayValue = (field) => {
  if (field.type === 'secret') return field.value ? 'Set' : 'Not set';
  if (field.type === 'boolean') return field.value ? 'On' : 'Off';
  if (empty(field.value)) return 'Not set';
  if (field.type === 'list') return field.value.join(', ');
  return String(field.value);
};

const SettingRow = ({ field }) => (
  <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '220px minmax(0, 1fr)' }, gap: { xs: 0.25, sm: 2 },
    py: 1, borderTop: 1, borderColor: 'divider', '&:first-of-type': { borderTop: 0 } }}>
    <Box>
      <Typography variant="body2">{field.label}</Typography>
      <Typography variant="caption" color="text.secondary" sx={{ fontFamily: 'monospace' }}>{field.key}</Typography>
    </Box>
    <Box sx={{ minWidth: 0 }}>
      <Typography
        variant="body2"
        color={empty(field.value) || (field.type === 'secret' && !field.value) ? 'text.secondary' : 'text.primary'}
        sx={{ wordBreak: 'break-all', fontFamily: field.type === 'path' ? 'monospace' : undefined }}
      >
        {displayValue(field)}
      </Typography>
      {field.help && <Typography variant="caption" color="text.secondary">{field.help}</Typography>}
    </Box>
  </Box>
);

export default function Settings() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [sections, setSections] = useState(null);
  const [error, setError] = useState(null);
  const [version, setVersion] = useState(0); // bump to load again

  useEffect(() => {
    let cancelled = false;
    apiService.getSettingsCatalog()
      .then((list) => { if (!cancelled) { setSections(list); setError(null); } })
      .catch((err) => { if (!cancelled) { setError(errText(err)); setSections([]); } });
    return () => { cancelled = true; };
  }, [version]);

  const reload = useCallback(() => setVersion((v) => v + 1), []);
  const current = (sections || []).find((s) => s.id === searchParams.get('section')) || sections?.[0] || null;
  const openSection = (id) => setSearchParams((params) => {
    const next = new URLSearchParams(params);
    next.set('section', id);
    return next;
  }, { replace: true });

  return (
    <Box sx={{ maxWidth: 1100 }}>
      <ToolbarActions>
        <Tooltip title="Reload">
          <IconButton size="small" onClick={reload}><Refresh fontSize="small" /></IconButton>
        </Tooltip>
      </ToolbarActions>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {sections === null && <LinearProgress />}

      {current && (
        <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '200px minmax(0, 1fr)' } }}>
          <Paper variant="outlined" sx={{ borderRadius: '10px', p: 0.75 }}>
            <List dense disablePadding aria-label="Settings sections">
              {sections.map((s) => (
                <SourceListRow key={s.id} icon={SECTION_ICONS[s.icon] || SettingsIcon} label={s.label} current="true"
                               active={s.id === current.id} onClick={() => openSection(s.id)} />
              ))}
            </List>
          </Paper>
          <Box role="region" aria-label={current.label}>
            <Alert severity="info" variant="outlined" sx={{ mb: 2 }}>
              These values are set in <code>backend/.env</code>. Change the variable shown under a setting and restart
              the API.
            </Alert>
            {current.groups.map((g) => (
              <SettingCard key={g.title} title={g.title} description={g.description}>
                {g.fields.map((f) => <SettingRow key={f.key} field={f} />)}
              </SettingCard>
            ))}
          </Box>
        </Box>
      )}
    </Box>
  );
}
