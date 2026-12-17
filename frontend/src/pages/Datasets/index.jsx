// Upload datasets (CSV, Parquet, JSONL, JSON, TXT, or a ZIP such as an image folder) and hand them to the
// pipeline builder. Files are stored by the backend under DATA_STORAGE_PATH/uploads (GET/POST/DELETE /datasets).

import React, { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, Chip, IconButton, LinearProgress, Paper, Stack, Table, TableBody, TableCell,
  TableHead, TableRow, Tooltip, Typography,
} from '@mui/material';
import { CloudUpload, ContentCopy, DeleteOutline, PlayArrow } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../../services/api';
import { setBuilderPrefill } from '../../utils/builderPrefill';

const ACCEPT = '.csv,.parquet,.jsonl,.json,.txt,.zip';
const KIND_LABEL = {
  table: 'Table', text: 'Text', image_folder: 'Image folder', folder: 'Folder', file: 'File',
};

const fmtSize = (bytes) => {
  if (bytes < 1024) return `${bytes} B`;
  const units = ['KB', 'MB', 'GB'];
  let v = bytes / 1024;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
  return `${v.toFixed(v < 10 ? 1 : 0)} ${units[i]}`;
};

const errText = (err) => (typeof err?.detail === 'string' ? err.detail : err?.message || 'Request failed');

// Text goes through preprocessing first; tables and image folders train a Model Studio graph.
const builderTarget = (dataset) => (dataset.kind === 'text'
  ? { stage: 'preprocessing', config: { input_path: dataset.path }, label: 'Preprocess' }
  : { stage: 'training', config: { model_type: 'graph', dataset_path: dataset.path }, label: 'Train a graph' });

export default function Datasets() {
  const navigate = useNavigate();
  const input = useRef(null);
  const [datasets, setDatasets] = useState([]);
  const [loading, setLoading] = useState(true);
  const [progress, setProgress] = useState(null);
  const [message, setMessage] = useState(null);
  const [dragging, setDragging] = useState(false);

  const refresh = useCallback(async () => {
    try {
      setDatasets(await apiService.listDatasets());
    } catch (err) {
      setMessage({ severity: 'error', text: `Could not list datasets: ${errText(err)}` });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const first = setTimeout(refresh, 0);
    return () => clearTimeout(first);
  }, [refresh]);

  const upload = async (files) => {
    for (const file of Array.from(files || [])) {
      setProgress(0);
      try {
        const meta = await apiService.uploadDataset(file, setProgress);
        setMessage({ severity: 'success', text: `Uploaded ${meta.name} (${KIND_LABEL[meta.kind] || meta.kind}, ${fmtSize(meta.size_bytes)})` });
      } catch (err) {
        setMessage({ severity: 'error', text: `${file.name}: ${errText(err)}` });
      }
    }
    setProgress(null);
    refresh();
  };

  const remove = async (dataset) => {
    if (!window.confirm(`Delete ${dataset.name}? The files are removed from the server.`)) return;
    try {
      await apiService.deleteDataset(dataset.id);
      refresh();
    } catch (err) {
      setMessage({ severity: 'error', text: errText(err) });
    }
  };

  const openInBuilder = (dataset) => {
    const target = builderTarget(dataset);
    setBuilderPrefill(target.stage, target.config);
    navigate('/dashboard');
  };

  return (
    <Box sx={{ p: 3, maxWidth: 1200, mx: 'auto' }}>
      <Typography variant="h4" gutterBottom>Datasets</Typography>
      <Typography color="text.secondary" sx={{ mb: 2 }}>
        Upload a CSV, Parquet, JSONL, JSON or text file, or a ZIP (for an image folder, one sub-folder per class).
        Use it as the input of a pipeline step.
      </Typography>

      <Paper
        variant="outlined"
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); upload(e.dataTransfer.files); }}
        sx={{ p: 3, mb: 2, textAlign: 'center', borderStyle: 'dashed', borderWidth: 2,
          borderColor: dragging ? 'primary.main' : 'divider', bgcolor: dragging ? 'action.hover' : 'transparent' }}
      >
        <input ref={input} type="file" accept={ACCEPT} multiple hidden
               onChange={(e) => { upload(e.target.files); e.target.value = ''; }} />
        <Button variant="contained" startIcon={<CloudUpload />} disabled={progress !== null}
                onClick={() => input.current?.click()}>
          Choose files
        </Button>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>or drop them here</Typography>
        {progress !== null && (
          <LinearProgress sx={{ mt: 2 }} variant={progress > 0 ? "determinate" : "indeterminate"}
                          value={Math.round((progress || 0) * 100)} />
        )}
      </Paper>

      {message && (
        <Alert severity={message.severity} onClose={() => setMessage(null)} sx={{ mb: 2 }}>{message.text}</Alert>
      )}

      <Paper variant="outlined">
        {loading ? <LinearProgress /> : datasets.length === 0 ? (
          <Typography color="text.secondary" sx={{ p: 3 }}>No datasets uploaded yet.</Typography>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Kind</TableCell>
                <TableCell align="right">Size</TableCell>
                <TableCell align="right">Files</TableCell>
                <TableCell>Uploaded</TableCell>
                <TableCell align="right">Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {datasets.map((d) => {
                const target = builderTarget(d);
                return (
                  <TableRow key={d.id} hover>
                    <TableCell>
                      <Typography variant="body2">{d.name}</Typography>
                      <Typography variant="caption" color="text.secondary" sx={{ wordBreak: 'break-all' }}>{d.path}</Typography>
                    </TableCell>
                    <TableCell><Chip size="small" label={KIND_LABEL[d.kind] || d.kind} /></TableCell>
                    <TableCell align="right">{fmtSize(d.size_bytes)}</TableCell>
                    <TableCell align="right">{d.files.toLocaleString()}</TableCell>
                    <TableCell>{new Date(d.created_at * 1000).toLocaleString()}</TableCell>
                    <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                      <Button size="small" startIcon={<PlayArrow />} onClick={() => openInBuilder(d)}>{target.label}</Button>
                      <Tooltip title="Copy path">
                        <IconButton size="small" onClick={() => navigator.clipboard?.writeText(d.path)}>
                          <ContentCopy fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      <Tooltip title="Delete">
                        <IconButton size="small" onClick={() => remove(d)}><DeleteOutline fontSize="small" /></IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        )}
      </Paper>
      <Stack sx={{ mt: 1 }}>
        <Typography variant="caption" color="text.secondary">
          The server limits uploads to MAX_UPLOAD_MB (backend setting, 1024 MB by default).
        </Typography>
      </Stack>
    </Box>
  );
}
