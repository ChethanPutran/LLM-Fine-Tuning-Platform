// Pipeline template gallery (redesign screen "Templates"): cards filtered by modality and search, and a detail pane for
// the selected template with its steps, the inputs it needs and Use Template. Everything shown comes from
// GET /pipelines/templates; Use Template loads the template's stages onto the pipeline canvas.
import { useMemo, useState } from 'react';
import { Alert, Box, Button, InputAdornment, LinearProgress, TextField, Typography } from '@mui/material';
import { ArrowForward as ArrowIcon, Search as SearchIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, SegmentedControl, ToolbarActions } from '../../components/ui';
import MediaCard from '../../components/ui/MediaCard.jsx';
import { useApiData } from '../../hooks/useApiData';
import { readPersistentState, writePersistentState } from '../../hooks/usePersistentState';
import { isPreview } from '../../services/contractPreview.js';
import { runAction } from '../../utils/plannedAction';
import { rehydrateJobs } from '../../utils/rehydrateJobs';
import { listTemplates, instantiateTemplate } from './api';

// Card header tints, by position (presentation only).
const TINTS = ['#5E9BF0', '#6FBF8E', '#B08AD9', '#9C7BD0', '#F0A85E', '#7FB7C9'];
const ALL = 'all';
const BUILDER_KEY = 'builder.pipeline';

const matches = (t, q) =>
  !q || [t.name, t.description, ...(t.tags || []), ...(t.steps || []).map((s) => s.name)]
    .some((s) => String(s || '').toLowerCase().includes(q));

function TemplateCard({ template, index, selected, onSelect }) {
  return (
    <MediaCard
      tint={TINTS[index % TINTS.length]}
      tag={template.modality_label}
      title={template.name}
      description={template.description}
      meta={`${template.steps.length} steps`}
      disabled={template.disabled}
      selected={selected}
      onClick={onSelect}
    >
      {(template.tags || []).slice(0, 4).map((tag) => (
        <Box key={tag} component="span" sx={{ px: 0.9, py: 0.4, borderRadius: '5px', bgcolor: 'rgba(255,255,255,0.92)', fontSize: 10, fontWeight: 600, color: '#1D1D1F' }}>
          {tag}
        </Box>
      ))}
    </MediaCard>
  );
}

function StepFlow({ steps }) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, flexWrap: 'wrap' }}>
      {steps.map((step, i) => (
        <Box key={step.key} sx={{ display: 'flex', alignItems: 'center', gap: 0.5 }}>
          {i > 0 && <ArrowIcon sx={{ fontSize: 12, color: 'text.disabled' }} />}
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, px: 0.75, py: 0.25, borderRadius: '6px', border: 1, borderColor: 'divider', fontSize: 11 }}>
            <Box sx={{ width: 7, height: 7, borderRadius: '50%', bgcolor: step.color || 'text.disabled', flexShrink: 0 }} />
            {step.name}
          </Box>
        </Box>
      ))}
    </Box>
  );
}

function TemplateDetail({ template, onUse, busy }) {
  return (
    <Panel title={template.name}>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5 }}>
        <Typography variant="body2" sx={{ lineHeight: 1.45 }}>{template.description}</Typography>
        <Box>
          <Typography variant="overline" color="text.secondary">Steps</Typography>
          <StepFlow steps={template.steps} />
        </Box>
        {!!template.inputs.length && (
          <Box>
            <Typography variant="overline" color="text.secondary">You will need</Typography>
            {template.inputs.map((input) => (
              <Box key={`${input.step}.${input.field}`} sx={{ mb: 0.75 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>{input.label}</Typography>
                <Typography variant="caption" color="text.secondary">{input.help}</Typography>
              </Box>
            ))}
          </Box>
        )}
        {template.disabled && template.disabled_reason && <Alert severity="info">{template.disabled_reason}</Alert>}
        <Box sx={{ display: 'flex', gap: 1, pt: 0.5 }}>
          <Button variant="contained" onClick={onUse} disabled={busy || template.disabled}>Use Template</Button>
        </Box>
      </Box>
    </Panel>
  );
}

export default function Templates() {
  const navigate = useNavigate();
  const { data, error, loading } = useApiData(listTemplates);
  const [query, setQuery] = useState('');
  const [modality, setModality] = useState(ALL);
  const [selectedId, setSelectedId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);

  const templates = useMemo(() => data?.templates ?? [], [data]);
  const filters = [{ id: ALL, label: 'All' }, ...(data?.modalities ?? [])];
  const q = query.trim().toLowerCase();
  const shown = useMemo(
    () => templates.filter((t) => (modality === ALL || t.modality === modality) && matches(t, q)),
    [templates, modality, q],
  );
  const selected = shown.find((t) => t.id === selectedId) || shown[0] || null;

  const use = async () => {
    const current = readPersistentState(BUILDER_KEY, [], Array.isArray);
    if (current.length && !window.confirm(`Replace the ${current.length} stages on the pipeline canvas with "${selected.name}"?`)) return;
    setBusy(true);
    const outcome = await runAction(() => instantiateTemplate(selected.id));
    if (!outcome.data) {
      setBusy(false);
      setNotice(outcome);
      return;
    }
    // Register a job for each stage, as an imported pipeline does, so the canvas can run them.
    const stages = await rehydrateJobs(outcome.data.stages.map((s) => ({ ...s, status: 'pending' })));
    writePersistentState(BUILDER_KEY, stages);
    navigate('/dashboard?tab=builder');
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(data)} />
        <TextField
          size="small"
          placeholder="Search templates"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          sx={{ width: 200 }}
          slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
        />
      </ToolbarActions>

      {(loading || busy) && <LinearProgress />}
      {error && <Alert severity="error">Could not load the templates: {error.split('\n')[0].slice(0, 160)}</Alert>}
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      {filters.length > 2 && (
        <SegmentedControl options={filters} value={modality} onChange={setModality} ariaLabel="Data type" sx={{ alignSelf: 'flex-start' }} />
      )}

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) 320px' } }}>
        <Box sx={{ display: 'grid', gap: 1.75, gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))' }}>
          {shown.map((t, i) => (
            <TemplateCard key={t.id} template={t} index={i} selected={selected?.id === t.id} onSelect={() => setSelectedId(t.id)} />
          ))}
          {!loading && !error && shown.length === 0 && (
            <Typography variant="body2" color="text.secondary">
              {templates.length ? 'No template matches the filters.' : 'No templates yet.'}
            </Typography>
          )}
        </Box>
        {selected && <TemplateDetail template={selected} onUse={use} busy={busy} />}
      </Box>
    </Box>
  );
}
