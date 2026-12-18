// Projects are workspaces (ISS-0057): runs, datasets, models, graphs and artifacts stay inside the one that made them.
// The projects home starts a project from a template and lists the existing ones; a browser that has not opened a
// project yet starts here.
import { useEffect, useState } from 'react';
import {
  Alert, Box, Button, ButtonBase, Chip, CircularProgress, IconButton, Table, TableBody, TableCell, TableHead,
  TableRow, Tooltip, Typography,
} from '@mui/material';
import {
  AccountTree as CanvasIcon, Add as AddIcon, AutoAwesome as ModelIcon, DeleteOutline as DeleteIcon, Edit as EditIcon,
  ImageOutlined as ImageIcon, Notes as TextIcon, TableChartOutlined as TableIcon,
} from '@mui/icons-material';
import { Link as RouterLink } from 'react-router-dom';
import { apiService } from '../../services/api';
import { DEFAULT_PROJECT, getProjectId, isProjectChosen, openProject } from '../../services/project.js';
import ProjectDialog from '../../components/ProjectDialog.jsx';
import { Panel, ToolbarActions } from '../../components/ui';
import { setBuilderPrefill } from '../../utils/builderPrefill';

const errorText = (err) => err?.detail || err?.message || String(err);
// Pictures for the icon keys the backend's templates name (GET /projects/templates).
const TEMPLATE_ICONS = { canvas: CanvasIcon, image: ImageIcon, table: TableIcon, text: TextIcon };

const TemplateCard = ({ template, onClick }) => {
  const Icon = TEMPLATE_ICONS[template.icon] || CanvasIcon;
  return (
    <ButtonBase
      onClick={onClick}
      aria-label={`New project: ${template.label}`}
      sx={{
        display: 'flex', flexDirection: 'column', alignItems: 'flex-start', textAlign: 'left', gap: 0.75, p: 2,
        borderRadius: '10px', border: 1, borderColor: 'divider', bgcolor: 'background.paper',
        '&:hover': { borderColor: 'primary.main' },
      }}
    >
      <Icon color="primary" />
      <Typography sx={{ fontSize: 14, fontWeight: 600 }}>{template.label}</Typography>
      <Typography variant="body2" color="text.secondary">{template.description}</Typography>
    </ButtonBase>
  );
};

export default function Projects() {
  const [projects, setProjects] = useState(null);
  const [templates, setTemplates] = useState([]);
  const [error, setError] = useState(null);
  // { project } to edit, { template } (or {}) to create; ?new=1 (the onboarding checklist) opens the create sheet.
  const [dialog, setDialog] = useState(() => (new URLSearchParams(window.location.search).get('new') ? {} : null));
  const current = isProjectChosen() ? getProjectId() : null;

  const [version, setVersion] = useState(0); // bump to list again
  const load = () => setVersion((v) => v + 1);

  useEffect(() => {
    let cancelled = false;
    apiService.listProjects()
      .then((list) => { if (!cancelled) { setProjects(list); setError(null); } })
      .catch((err) => { if (!cancelled) { setError(errorText(err)); setProjects([]); } });
    return () => { cancelled = true; };
  }, [version]);

  useEffect(() => {
    let cancelled = false;
    apiService.listProjectTemplates()
      .then((list) => { if (!cancelled) setTemplates(list); })
      .catch((err) => { if (!cancelled) setError(errorText(err)); });
    return () => { cancelled = true; };
  }, []);

  const remove = async (project) => {
    if (!window.confirm(`Delete the project "${project.name}"? Only an empty project can be deleted.`)) return;
    try {
      await apiService.deleteProject(project.id);
      if (project.id === current) openProject(DEFAULT_PROJECT, '/projects');
      else load();
    } catch (err) {
      setError(errorText(err));
    }
  };

  // A new project opens where its template starts (the builder with a stage chosen, or Datasets); with no template,
  // on its overview.
  const startProject = (saved, template) => {
    if (template?.prefill) setBuilderPrefill(template.prefill.stage, template.prefill.config, saved.id);
    openProject(saved.id, template?.path);
  };

  const ordered = (projects || []).slice().sort((a, b) => {
    if (a.id === DEFAULT_PROJECT) return 1; // the shared default last: new work goes into named projects
    if (b.id === DEFAULT_PROJECT) return -1;
    return String(b.created_at || '').localeCompare(String(a.created_at || ''));
  });

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2.5, maxWidth: 1200 }}>
      <ToolbarActions>
        {current && <Button variant="outlined" startIcon={<ModelIcon />} component={RouterLink} to="/new">New model</Button>}
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setDialog({})}>New project</Button>
      </ToolbarActions>

      <Box>
        <Typography sx={{ fontSize: 22, fontWeight: 700 }}>Start a project</Typography>
        <Typography color="text.secondary" variant="body2" sx={{ mt: 0.5, maxWidth: 760 }}>
          Build, train, evaluate and deploy a model for images, tables or text. A project keeps its own pipelines,
          runs, datasets, models and artifacts.
        </Typography>
      </Box>

      <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' } }}>
        {templates.map((t) => (
          <TemplateCard key={t.id} template={t} onClick={() => setDialog({ template: t })} />
        ))}
      </Box>

      {error && <Alert severity="error" onClose={() => setError(null)}>{error}</Alert>}

      <Panel title="Recent" bodySx={{ px: 0, pb: 0.5 }}>
        {projects === null ? <Box sx={{ p: 2 }}><CircularProgress size={20} /></Box> : (
          <Table size="small" aria-label="Projects">
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Your role</TableCell>
                <TableCell>Created</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {ordered.map((p) => {
                const isCurrent = p.id === current;
                const isDefault = p.id === DEFAULT_PROJECT;
                return (
                  <TableRow key={p.id} hover onClick={() => openProject(p.id)} sx={{ cursor: 'pointer' }}
                            aria-label={`Open ${p.name}`}>
                    <TableCell sx={{ maxWidth: 420 }}>
                      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                        <Typography variant="body2" fontWeight={600} noWrap>{isDefault ? 'Default' : p.name}</Typography>
                        {isCurrent && <Chip size="small" color="primary" label="Open" />}
                      </Box>
                      <Typography variant="caption" color="text.secondary" noWrap component="div">
                        {p.description || (isDefault ? 'Shared project; work from before projects existed is here.' : 'No description')}
                      </Typography>
                    </TableCell>
                    <TableCell>{p.role}</TableCell>
                    <TableCell sx={{ whiteSpace: 'nowrap' }}>
                      {p.created_at ? new Date(p.created_at).toLocaleDateString() : ''}
                    </TableCell>
                    <TableCell align="right" sx={{ whiteSpace: 'nowrap' }} onClick={(e) => e.stopPropagation()}>
                      {p.role === 'admin' && !isDefault && (
                        <>
                          <Tooltip title="Edit">
                            <IconButton size="small" aria-label={`Edit ${p.name}`} onClick={() => setDialog({ project: p })}><EditIcon fontSize="small" /></IconButton>
                          </Tooltip>
                          <Tooltip title="Delete (only when empty)">
                            <IconButton size="small" aria-label={`Delete ${p.name}`} onClick={() => remove(p)}><DeleteIcon fontSize="small" /></IconButton>
                          </Tooltip>
                        </>
                      )}
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        )}
        {projects?.length === 0 && !error && (
          <Typography color="text.secondary" variant="body2" sx={{ px: 2, pb: 1.5 }}>No projects yet. Start one above.</Typography>
        )}
      </Panel>

      {dialog && (
        <ProjectDialog
          open
          project={dialog.project || null}
          initialTemplateId={dialog.template?.id || null}
          onClose={() => setDialog(null)}
          onDone={(saved, template) => {
            setDialog(null);
            if (dialog.project) load();
            else startProject(saved, template);
          }}
        />
      )}
    </Box>
  );
}
