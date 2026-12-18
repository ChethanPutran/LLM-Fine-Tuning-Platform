// Projects are workspaces (ISS-0057): runs, datasets, models, graphs and artifacts stay inside the one that made them.
// This page lists them, creates them and opens one; a browser that has not opened a project yet starts here.
import { useEffect, useState } from 'react';
import {
  Alert, Box, Button, Card, CardActionArea, CardActions, CardContent, Chip, CircularProgress, Container, Grid,
  IconButton, Stack, Tooltip, Typography,
} from '@mui/material';
import { Add as AddIcon, DeleteOutline as DeleteIcon, Edit as EditIcon, FolderOpen as FolderIcon } from '@mui/icons-material';
import { apiService } from '../../services/api';
import { DEFAULT_PROJECT, getProjectId, isProjectChosen, openProject } from '../../services/project.js';
import ProjectDialog from '../../components/ProjectDialog.jsx';

const errorText = (err) => err?.detail || err?.message || String(err);

export default function Projects() {
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState(null);
  const [dialog, setDialog] = useState(null); // { project } to edit, {} to create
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

  const ordered = (projects || []).slice().sort((a, b) => {
    if (a.id === DEFAULT_PROJECT) return 1; // the shared default last: new work goes into named projects
    if (b.id === DEFAULT_PROJECT) return -1;
    return String(b.created_at || '').localeCompare(String(a.created_at || ''));
  });

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 1 }}>
        <Typography variant="h4" sx={{ flexGrow: 1 }}>Projects</Typography>
        <Button variant="contained" startIcon={<AddIcon />} onClick={() => setDialog({})}>New project</Button>
      </Stack>
      <Typography color="text.secondary" sx={{ mb: 3 }}>
        {current
          ? 'Each project keeps its own pipelines, runs, datasets, models and artifacts. Open one to work in it.'
          : 'Create a project to start, or open an existing one. Everything you build, run and produce stays inside it.'}
      </Typography>
      {error && <Alert severity="error" onClose={() => setError(null)} sx={{ mb: 2 }}>{error}</Alert>}
      {projects === null && <CircularProgress />}
      <Grid container spacing={2}>
        {ordered.map((p) => {
          const isCurrent = p.id === current;
          const isDefault = p.id === DEFAULT_PROJECT;
          const canAdmin = p.role === 'admin';
          return (
            <Grid item key={p.id} xs={12} sm={6} md={4}>
              <Card variant="outlined" sx={{ height: '100%', display: 'flex', flexDirection: 'column', borderColor: isCurrent ? 'primary.main' : undefined }}>
                <CardActionArea onClick={() => openProject(p.id)} sx={{ flexGrow: 1 }} aria-label={`Open ${p.name}`}>
                  <CardContent>
                    <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
                      <FolderIcon color={isCurrent ? 'primary' : 'action'} />
                      <Typography variant="h6" noWrap sx={{ flexGrow: 1 }}>{isDefault ? 'Default' : p.name}</Typography>
                      {isCurrent && <Chip size="small" color="primary" label="Open" />}
                    </Stack>
                    <Typography variant="body2" color="text.secondary" sx={{ minHeight: 40 }}>
                      {p.description || (isDefault ? 'Shared project; work from before projects existed is here.' : 'No description')}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {p.created_at ? `Created ${new Date(p.created_at).toLocaleDateString()} · ` : ''}your role: {p.role}
                    </Typography>
                  </CardContent>
                </CardActionArea>
                {canAdmin && !isDefault && (
                  <CardActions sx={{ justifyContent: 'flex-end' }}>
                    <Tooltip title="Edit">
                      <IconButton size="small" aria-label={`Edit ${p.name}`} onClick={() => setDialog({ project: p })}><EditIcon fontSize="small" /></IconButton>
                    </Tooltip>
                    <Tooltip title="Delete (only when empty)">
                      <IconButton size="small" aria-label={`Delete ${p.name}`} onClick={() => remove(p)}><DeleteIcon fontSize="small" /></IconButton>
                    </Tooltip>
                  </CardActions>
                )}
              </Card>
            </Grid>
          );
        })}
      </Grid>
      {projects?.length === 0 && !error && (
        <Box sx={{ textAlign: 'center', py: 6 }}>
          <Typography color="text.secondary">No projects yet.</Typography>
        </Box>
      )}
      {dialog && (
        <ProjectDialog
          open
          project={dialog.project || null}
          onClose={() => setDialog(null)}
          onDone={(saved) => {
            setDialog(null);
            if (dialog.project) load();
            else openProject(saved.id);
          }}
        />
      )}
    </Container>
  );
}
