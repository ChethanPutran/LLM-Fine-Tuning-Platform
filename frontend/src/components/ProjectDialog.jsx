// Create a project (redesign "New Project": name, description, a starting point and initial members), or rename one /
// change its description (ISS-0057). The starting points are the backend's (GET /projects/templates); a "copy" entry
// asks for the project to copy from; people come from GET /projects/candidates.
import { useEffect, useState } from 'react';
import {
  Alert, Autocomplete, Box, Button, ButtonBase, Checkbox, Dialog, DialogActions, DialogContent, FormControlLabel,
  MenuItem, Stack, TextField, Tooltip, Typography,
} from '@mui/material';
import { apiService } from '../services/api';
import { isPreview } from '../services/contractPreview.js';
import { DEFAULT_PROJECT } from '../services/project.js';
import PreviewBadge from './ui/PreviewBadge.jsx';
import FormRow from './ui/FormRow.jsx';

const errorText = (err) => err?.detail || err?.message || String(err);

function StartTile({ template, selected, onSelect }) {
  const tile = (
    <ButtonBase
      role="radio"
      aria-checked={selected}
      disabled={template.disabled}
      onClick={onSelect}
      sx={{
        width: '100%', height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 0.5,
        textAlign: 'left', p: 1.25, borderRadius: '8px', border: selected ? 2 : 1,
        borderColor: selected ? 'primary.main' : 'divider', bgcolor: selected ? 'action.selected' : 'background.paper',
        opacity: template.disabled ? 0.55 : 1,
      }}
    >
      <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{template.label}</Typography>
      <Typography variant="caption" sx={{ display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical', overflow: 'hidden' }}>
        {template.subtitle || template.description}
      </Typography>
    </ButtonBase>
  );
  return template.disabled && template.disabled_reason
    ? <Tooltip title={template.disabled_reason}><span>{tile}</span></Tooltip>
    : tile;
}

/**
 * `project` given: edit it. Otherwise create one, starting from `initialTemplateId` when given.
 * `onDone(project, template)` gets the saved project and, on create, the chosen starting point.
 * Mount it only while open (or give it a `key`), so the fields start from `project` each time.
 */
export default function ProjectDialog({ open, project = null, initialTemplateId = null, onClose, onDone }) {
  const creating = !project;
  const [name, setName] = useState(project?.name || '');
  const [description, setDescription] = useState(project?.description || '');
  const [templates, setTemplates] = useState([]);
  const [templateId, setTemplateId] = useState(initialTemplateId);
  const [projects, setProjects] = useState([]);
  const [copyFrom, setCopyFrom] = useState('');
  const [onlyMe, setOnlyMe] = useState(true);
  const [candidates, setCandidates] = useState({ items: [], preview: false });
  const [members, setMembers] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!creating) return undefined;
    let cancelled = false;
    apiService.listProjectTemplates()
      .then((list) => {
        if (cancelled) return;
        setTemplates(list || []);
        setTemplateId((cur) => cur ?? (list || []).find((t) => !t.disabled)?.id ?? null);
      })
      .catch((err) => !cancelled && setError(errorText(err)));
    apiService.listProjects().then((list) => !cancelled && setProjects(list || [])).catch(() => {});
    return () => { cancelled = true; };
  }, [creating]);

  useEffect(() => {
    if (!creating || onlyMe) return undefined;
    let cancelled = false;
    apiService.request('/projects/candidates')
      .then((list) => !cancelled && setCandidates({ items: Array.isArray(list) ? list : [], preview: isPreview(list) }))
      .catch((err) => !cancelled && setError(errorText(err)));
    return () => { cancelled = true; };
  }, [creating, onlyMe]);

  const template = templates.find((t) => t.id === templateId) || null;
  const copying = template?.kind === 'copy';

  const save = async (event) => {
    event.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const body = { name: name.trim(), description: description.trim() || null };
      if (creating) {
        if (template && !copying) body.template_id = template.id;
        if (copying && copyFrom) body.copy_from_project_id = copyFrom;
        if (!onlyMe && members.length) body.member_ids = members.map((m) => m.id);
      }
      const saved = creating ? await apiService.createProject(body) : await apiService.updateProject(project.id, body);
      if (isPreview(saved)) throw new Error('Not available yet: the backend for this action is planned.');
      onDone(saved, creating ? template : null);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} fullWidth maxWidth="sm">
      <form onSubmit={save}>
        <DialogContent sx={{ px: 3.5, pt: 3, display: 'flex', flexDirection: 'column', gap: 2.25 }}>
          <Box>
            <Typography component="h2" sx={{ fontSize: 17, fontWeight: 700 }}>{creating ? 'New Project' : 'Edit project'}</Typography>
            {creating && (
              <Typography color="text.secondary" sx={{ fontSize: 13, mt: 0.5 }}>
                Everything you build, run and produce in a project stays in it.
              </Typography>
            )}
          </Box>
          {error && <Alert severity="error">{error}</Alert>}
          <Box sx={{ display: 'grid', gridTemplateColumns: '110px minmax(0, 1fr)', gap: '12px 14px', alignItems: 'center' }}>
            <FormRow label="Name:" htmlFor="np-name">
              <TextField id="np-name" autoFocus required fullWidth size="small" value={name}
                         onChange={(e) => setName(e.target.value)} slotProps={{ htmlInput: { maxLength: 255 } }} />
            </FormRow>
            <FormRow label="Description:" htmlFor="np-desc" top>
              <TextField id="np-desc" fullWidth size="small" multiline minRows={3} value={description}
                         placeholder="What this project is for (optional)"
                         onChange={(e) => setDescription(e.target.value)} slotProps={{ htmlInput: { maxLength: 2000 } }} />
            </FormRow>
            {creating && (
              <FormRow label="Start from:" top>
                <Box role="radiogroup" aria-label="Start from" sx={{ display: 'grid', gap: 1, gridTemplateColumns: 'repeat(3, minmax(0, 1fr))' }}>
                  {templates.map((t) => (
                    <StartTile key={t.id} template={t} selected={t.id === templateId} onSelect={() => setTemplateId(t.id)} />
                  ))}
                </Box>
                {copying && (
                  <TextField select size="small" fullWidth label="Project to copy" value={copyFrom} sx={{ mt: 1.5 }}
                             onChange={(e) => setCopyFrom(e.target.value)}>
                    {projects.filter((p) => p.id !== DEFAULT_PROJECT).map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
                  </TextField>
                )}
              </FormRow>
            )}
            {creating && (
              <FormRow label="Members:" top>
                <Stack spacing={1}>
                  <FormControlLabel
                    control={<Checkbox size="small" checked={onlyMe} onChange={(e) => setOnlyMe(e.target.checked)} />}
                    label={<Typography sx={{ fontSize: 13 }}>Only me for now (add people later in Access)</Typography>}
                  />
                  {!onlyMe && (
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                      <Autocomplete
                        multiple
                        size="small"
                        fullWidth
                        options={candidates.items}
                        value={members}
                        onChange={(_, v) => setMembers(v)}
                        getOptionLabel={(c) => `${c.name} <${c.email}>`}
                        isOptionEqualToValue={(a, b) => a.id === b.id}
                        renderInput={(params) => <TextField {...params} placeholder="Add people" />}
                      />
                      <PreviewBadge show={candidates.preview} />
                    </Box>
                  )}
                </Stack>
              </FormRow>
            )}
          </Box>
        </DialogContent>
        <DialogActions sx={{ px: 3.5, pb: 2.5 }}>
          <Button variant="outlined" onClick={onClose} disabled={busy}>Cancel</Button>
          <Button type="submit" variant="contained" disabled={busy || !name.trim() || (copying && !copyFrom)}>
            {creating ? 'Create Project' : 'Save'}
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}
