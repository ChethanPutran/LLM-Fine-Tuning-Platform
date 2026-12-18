// Chooses the project the whole UI works in (ISS-0045). Switching reloads the app so every page refetches.
import React, { useEffect, useState } from 'react';
import { Box, MenuItem, TextField } from '@mui/material';
import { apiService } from '../services/api';
import { DEFAULT_PROJECT, getProjectId, setProjectId } from '../services/project.js';

export default function ProjectSwitcher() {
  const [projects, setProjects] = useState(null);
  const current = getProjectId();

  useEffect(() => {
    let cancelled = false;
    apiService.listProjects()
      .then((list) => {
        if (cancelled) return;
        setProjects(list);
        // A project that was deleted or that the user left: back to the shared default.
        if (!list.some((p) => p.id === current)) {
          setProjectId(DEFAULT_PROJECT);
          window.location.reload();
        }
      })
      .catch(() => !cancelled && setProjects([]));
    return () => { cancelled = true; };
  }, [current]);

  if (!projects || projects.length < 2) return null;
  return (
    <Box sx={{ px: 2, py: 1.5 }}>
      <TextField
        select
        size="small"
        fullWidth
        label="Project"
        value={current}
        onChange={(e) => {
          setProjectId(e.target.value);
          window.location.reload();
        }}
      >
        {projects.map((p) => (
          <MenuItem key={p.id} value={p.id}>{p.name} ({p.role})</MenuItem>
        ))}
      </TextField>
    </Box>
  );
}
