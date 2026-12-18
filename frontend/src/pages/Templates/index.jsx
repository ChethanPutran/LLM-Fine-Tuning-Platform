// Pipeline template gallery (redesign screen "Templates"): cards filtered by search, and a detail pane for the
// selected template with Use Template. Everything shown comes from GET /pipelines/templates.
import { useEffect, useMemo, useState } from 'react';
import { Alert, Box, Button, ButtonBase, Chip, InputAdornment, LinearProgress, TextField, Typography } from '@mui/material';
import { Search as SearchIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import { isPreview } from '../../services/contractPreview.js';
import { errorText, outcomeNotice, runAction } from '../../utils/plannedActions';
import { listTemplates, instantiateTemplate } from './api';

// Card header tints, by position (presentation only).
const TINTS = ['#5E9BF0', '#6FBF8E', '#B08AD9', '#9C7BD0', '#F0A85E', '#7FB7C9'];

const matches = (t, q) => !q || [t.name, t.description, ...(t.tags || [])].some((s) => String(s || '').toLowerCase().includes(q));

function TemplateCard({ template, index, selected, onSelect }) {
  const tint = TINTS[index % TINTS.length];
  return (
    <ButtonBase
      onClick={onSelect}
      aria-pressed={selected}
      sx={{
        display: 'flex', flexDirection: 'column', alignItems: 'stretch', textAlign: 'left', borderRadius: '12px',
        overflow: 'hidden', border: selected ? 2 : 1, borderColor: selected ? 'primary.main' : 'divider',
        bgcolor: 'background.paper', opacity: template.disabled ? 0.6 : 1,
      }}
    >
      <Box sx={{ height: 84, background: `linear-gradient(135deg, ${tint}, ${tint}CC)`, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 0.75, flexWrap: 'wrap', px: 1 }}>
        {(template.tags || []).slice(0, 4).map((tag) => (
          <Box key={tag} component="span" sx={{ px: 0.9, py: 0.4, borderRadius: '5px', bgcolor: 'rgba(255,255,255,0.92)', fontSize: 10, fontWeight: 600, color: '#1D1D1F' }}>
            {tag}
          </Box>
        ))}
      </Box>
      <Box sx={{ p: 1.5, pt: 1.25, display: 'flex', flexDirection: 'column', gap: 0.5 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }} noWrap>{template.name || template.id}</Typography>
          {typeof template.nodes === 'number' && <Chip size="small" label={`${template.nodes} steps`} />}
        </Box>
        <Typography variant="body2" color="text.secondary" sx={{ lineHeight: 1.4 }}>{template.description}</Typography>
      </Box>
    </ButtonBase>
  );
}

function TemplateDetail({ template, onUse, busy }) {
  return (
    <Panel title={template.name || template.id}>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, fontSize: 12 }}>
        <Typography variant="body2" sx={{ lineHeight: 1.45 }}>{template.description}</Typography>
        {typeof template.nodes === 'number' && (
          <Box>
            <Typography variant="overline" color="text.secondary">Pipeline</Typography>
            <Typography variant="body2">{template.nodes} steps</Typography>
          </Box>
        )}
        {!!template.tags?.length && (
          <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
            {template.tags.map((tag) => <Chip key={tag} size="small" variant="outlined" label={tag} />)}
          </Box>
        )}
        <Box sx={{ display: 'flex', gap: 1, pt: 0.5 }}>
          <Button variant="contained" onClick={onUse} disabled={busy || template.disabled}>Use Template</Button>
        </Box>
      </Box>
    </Panel>
  );
}

export default function Templates() {
  const navigate = useNavigate();
  const [state, setState] = useState({ loading: true, templates: [], preview: false, error: null });
  const [query, setQuery] = useState('');
  const [selectedId, setSelectedId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listTemplates()
      .then(({ templates, data }) => { if (!cancelled) setState({ loading: false, templates, preview: isPreview(data), error: null }); })
      .catch((err) => { if (!cancelled) setState({ loading: false, templates: [], preview: false, error: errorText(err) }); });
    return () => { cancelled = true; };
  }, []);

  const q = query.trim().toLowerCase();
  const shown = useMemo(() => state.templates.filter((t) => matches(t, q)), [state.templates, q]);
  const selected = shown.find((t) => t.id === selectedId) || shown[0] || null;

  const use = async () => {
    setBusy(true);
    const outcome = await runAction(() => instantiateTemplate(selected.id));
    setBusy(false);
    if (outcome.data) navigate('/dashboard?tab=builder');
    else setNotice(outcomeNotice(outcome));
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={state.preview} />
        <TextField
          size="small"
          placeholder="Search templates"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          sx={{ width: 200 }}
          slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
        />
      </ToolbarActions>

      {state.loading && <LinearProgress />}
      {state.error && <Alert severity="error">Could not load the templates: {state.error.split('\n')[0].slice(0, 160)}</Alert>}
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) 300px' } }}>
        <Box sx={{ display: 'grid', gap: 1.75, gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))' }}>
          {shown.map((t, i) => (
            <TemplateCard key={t.id} template={t} index={i} selected={selected?.id === t.id} onSelect={() => setSelectedId(t.id)} />
          ))}
          {!state.loading && !state.error && shown.length === 0 && (
            <Typography variant="body2" color="text.secondary">
              {state.templates.length ? 'No template matches the search.' : 'No templates yet.'}
            </Typography>
          )}
        </Box>
        {selected && <TemplateDetail template={selected} onUse={use} busy={busy} />}
      </Box>
    </Box>
  );
}
