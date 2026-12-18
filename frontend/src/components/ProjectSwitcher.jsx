// The sidebar's project list (ISS-0045, ISS-0057): like a list of chats, each project is a workspace the whole UI
// works in. Opening one reloads the app so every page refetches in it.
import { useEffect, useState } from 'react';
import { Box, IconButton, List, ListItemButton, ListItemIcon, ListItemText, ListSubheader, Tooltip } from '@mui/material';
import { Add as AddIcon, Folder as FolderIcon, FolderOpen as FolderOpenIcon, ViewList as AllIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import { DEFAULT_PROJECT, getProjectId, isProjectChosen, openProject, setProjectId } from '../services/project.js';
import ProjectDialog from './ProjectDialog.jsx';

const SHOWN = 6; // the rest are on the projects page

export default function ProjectSwitcher({ onNavigate }) {
  const [projects, setProjects] = useState(null);
  const [creating, setCreating] = useState(false);
  const navigate = useNavigate();
  const chosen = isProjectChosen();
  const current = getProjectId(); // before a first choice this is default, but nothing is shown as open

  useEffect(() => {
    let cancelled = false;
    apiService.listProjects()
      .then((list) => {
        if (cancelled) return;
        setProjects(list);
        // A project that was deleted or that the user left: back to the projects page.
        if (chosen && !list.some((p) => p.id === current)) {
          setProjectId(DEFAULT_PROJECT);
          window.location.assign('/projects');
        }
      })
      .catch(() => !cancelled && setProjects([]));
    return () => { cancelled = true; };
  }, [chosen, current]);

  const named = (projects || [])
    .filter((p) => p.id !== DEFAULT_PROJECT)
    .sort((a, b) => String(b.created_at || '').localeCompare(String(a.created_at || '')));
  const defaultProject = (projects || []).find((p) => p.id === DEFAULT_PROJECT);
  // The open project is always listed, then the newest others.
  const shown = [
    ...named.filter((p) => p.id === current),
    ...named.filter((p) => p.id !== current).slice(0, SHOWN - (current === DEFAULT_PROJECT ? 0 : 1)),
  ];
  if (defaultProject) shown.push(defaultProject);

  return (
    <Box>
      <List
        dense
        subheader={(
          <ListSubheader sx={{ display: 'flex', alignItems: 'center', lineHeight: '36px', bgcolor: 'transparent' }}>
            <Box sx={{ flexGrow: 1 }}>Projects</Box>
            <Tooltip title="New project">
              <IconButton size="small" edge="end" aria-label="New project" onClick={() => setCreating(true)}>
                <AddIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </ListSubheader>
        )}
      >
        {shown.map((p) => {
          const active = chosen && p.id === current;
          return (
            <ListItemButton
              key={p.id}
              selected={active}
              onClick={() => (active ? navigate('/dashboard') : openProject(p.id))}
              sx={{ py: 0.25 }}
            >
              <ListItemIcon sx={{ minWidth: 32, color: active ? 'primary.main' : 'inherit' }}>
                {active ? <FolderOpenIcon fontSize="small" /> : <FolderIcon fontSize="small" />}
              </ListItemIcon>
              <ListItemText
                primary={p.id === DEFAULT_PROJECT ? 'Default' : p.name}
                slotProps={{ primary: { noWrap: true, fontWeight: active ? 600 : 400 } }}
              />
            </ListItemButton>
          );
        })}
        <ListItemButton
          onClick={() => { navigate('/projects'); onNavigate?.(); }}
          sx={{ py: 0.25 }}
        >
          <ListItemIcon sx={{ minWidth: 32 }}><AllIcon fontSize="small" /></ListItemIcon>
          <ListItemText primary="All projects" />
        </ListItemButton>
      </List>
      {creating && (
        <ProjectDialog open onClose={() => setCreating(false)} onDone={(saved) => openProject(saved.id)} />
      )}
    </Box>
  );
}
