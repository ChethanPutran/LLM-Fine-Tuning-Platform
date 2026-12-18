// Settings as the design's preferences window: a toolbar of icon tabs (the catalog's sections) over a form of right-
// aligned "Label:" rows. Everything comes from GET /settings/catalog; the section is in the URL (?section=storage).
// Values are set in backend/.env, so the form is read-only and each control names the variable that sets it.
import { useCallback, useEffect, useState } from 'react';
import { Alert, Box, IconButton, LinearProgress, Paper, Tooltip, Typography } from '@mui/material';
import { Refresh } from '@mui/icons-material';
import { useSearchParams } from 'react-router-dom';
import { apiService } from '../../services/api';
import { DesignIcon, PageHeading, ToolbarActions, designPageSx } from '../../components/ui';
import { MONO_STACK } from '../../components/Theme';

// Pictures for the icon keys the catalog names.
const SECTION_ICONS = {
  general: 'settingsGeneral', execution: 'settingsCompute', storage: 'settingsStorage', security: 'settingsAccess',
  deployment: 'settingsDeploy',
};

const errText = (err) => (typeof err?.detail === 'string' ? err.detail : err?.message || 'Request failed');
const textValue = (field) => (field.type === 'list' ? (field.value || []).join(', ') : String(field.value ?? ''));

// The design's text box: 24 px high, 6 px padding, a 1 px frame line.
const boxSx = {
  height: 24, px: '6px', border: 1, borderColor: 'line.frame', borderRadius: '5px', font: 'inherit', fontSize: 13,
  color: 'text.primary', bgcolor: 'background.paper', boxSizing: 'content-box', outline: 'none',
};
const hintSx = { fontSize: 11, color: 'text.secondary' };
const lineSx = { display: 'flex', gap: '8px', alignItems: 'center' };

function Control({ field }) {
  const title = `Set by ${field.key} in backend/.env`;
  if (field.type === 'choice') {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        {field.options.map((o) => (
          <Box component="label" key={o.value} sx={lineSx} title={title}>
            <input type="radio" name={field.key} checked={field.value === o.value} readOnly />{o.label}
          </Box>
        ))}
        {field.help && <Box component="span" sx={hintSx}>{field.help}</Box>}
      </Box>
    );
  }
  if (field.type === 'boolean') {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
        <Box component="label" sx={lineSx} title={title}>
          <input type="checkbox" checked={Boolean(field.value)} readOnly />{field.help || 'On'}
        </Box>
      </Box>
    );
  }
  if (field.type === 'secret') {
    return (
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <span>{field.value ? 'Set' : 'Not set'}</span>
        <Box component="span" sx={hintSx}>Secret values are never shown.</Box>
      </Box>
    );
  }
  if (field.type === 'number') {
    return (
      <Box sx={lineSx}>
        <Box component="input" id={`s-${field.key}`} value={textValue(field)} readOnly title={title} sx={{ ...boxSx, width: 48 }} />
        {field.help && <Box component="span" sx={{ color: 'text.secondary' }}>{field.help}</Box>}
      </Box>
    );
  }
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
      <Box
        component="input" id={`s-${field.key}`} value={textValue(field)} placeholder="Not set" readOnly title={title}
        sx={{ ...boxSx, width: 320, maxWidth: '100%', fontFamily: field.type === 'path' ? MONO_STACK : 'inherit', fontSize: field.type === 'path' ? 12 : 13 }}
      />
      {field.help && <Box component="span" sx={hintSx}>{field.help}</Box>}
    </Box>
  );
}

// The label column: right-aligned "Label:", nudged to the first line of its control as the design does.
const labelPad = (field) => ({ choice: '2px', boolean: 0, secret: 0 }[field.type] ?? '4px');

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
    <Box sx={{ ...designPageSx(16, 20) }}>
      <PageHeading title="Settings" subtitle="The configuration in effect · set in backend/.env" />
      <ToolbarActions>
        <Tooltip title="Reload">
          <IconButton size="small" onClick={reload}><Refresh fontSize="small" /></IconButton>
        </Tooltip>
      </ToolbarActions>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
      {sections === null && <LinearProgress />}

      {current && (
        <Paper
          variant="outlined"
          sx={{ maxWidth: 900, mx: 'auto', borderRadius: '12px', borderColor: 'line.frame', overflow: 'hidden', display: 'flex', flexDirection: 'column' }}
        >
          <Box sx={{ bgcolor: 'background.note', borderBottom: 1, borderColor: 'windowBar.line', p: '10px 14px 6px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            <Typography component="h2" sx={{ textAlign: 'center', fontSize: 13, fontWeight: 600 }}>{current.label}</Typography>
            <Box role="tablist" aria-label="Settings" sx={{ display: 'flex', justifyContent: 'center', gap: '4px', flexWrap: 'wrap' }}>
              {sections.map((s) => {
                const on = s.id === current.id;
                return (
                  <Box
                    component="button" type="button" role="tab" aria-selected={on} key={s.id} onClick={() => openSection(s.id)}
                    sx={{
                      display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '4px', width: 76, p: '6px 0',
                      borderRadius: '7px', fontSize: 11, font: 'inherit', fontFamily: 'inherit', border: 0, cursor: 'pointer',
                      bgcolor: on ? 'windowBar.tabOn' : 'transparent', color: on ? 'primary.main' : 'windowBar.tab',
                      '&:focus-visible': { outline: 2, outlineColor: 'primary.main' },
                    }}
                  >
                    <DesignIcon name={SECTION_ICONS[s.icon] || 'settingsGeneral'} size={22} strokeWidth={1.6} color={on ? 'primary.main' : 'text.secondary'} />
                    <Box component="span" sx={{ fontSize: 11 }}>{s.label}</Box>
                  </Box>
                );
              })}
            </Box>
          </Box>

          <Box
            role="tabpanel" aria-label={current.label}
            sx={{ p: '26px 60px', display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '220px 1fr' }, gap: '16px', alignItems: 'start', fontSize: 13 }}
          >
            {current.groups.flatMap((g) => g.fields).map((field) => (
              <Box key={field.key} sx={{ display: 'contents' }}>
                <Box component="label" htmlFor={`s-${field.key}`} sx={{ textAlign: { sm: 'right' }, pt: labelPad(field) }}>{`${field.label}:`}</Box>
                <Control field={field} />
              </Box>
            ))}
            <Box sx={{ gridColumn: { sm: 2 }, ...hintSx }}>
              These values are set in backend/.env. Change a variable (each control names it) and restart the API.
            </Box>
          </Box>
        </Paper>
      )}
    </Box>
  );
}
