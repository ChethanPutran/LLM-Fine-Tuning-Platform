// Uploaded datasets (CSV, Parquet, JSONL, JSON, TXT, or a ZIP such as an image folder) as a list with a preview of the
// selected one, handed to the pipeline builder. Files live under DATA_STORAGE_PATH/uploads (/datasets API).

import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Alert, Box, Button, Chip, CircularProgress, IconButton, LinearProgress, Stack, Table, TableBody, TableCell,
  TableHead, TableRow, Tooltip, Typography,
} from '@mui/material';
import { CloudUpload, ContentCopy, DeleteOutline, PlayArrow } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../../services/api';
import { setBuilderPrefill } from '../../utils/builderPrefill';
import { FileDetails, Panel, ToolbarActions } from '../../components/ui';
import { formatBytes, formatTime } from '../../utils/format';

const ACCEPT = '.csv,.parquet,.jsonl,.json,.txt,.zip';
const KIND_LABEL = {
  table: 'Table', text: 'Text', image_folder: 'Image folder', folder: 'Folder', file: 'File',
};

const errText = (err) => (typeof err?.detail === 'string' ? err.detail : err?.message || 'Request failed');

// Text goes through preprocessing first; tables and image folders train a Model Studio graph.
const builderTarget = (dataset) => (dataset.kind === 'text'
  ? { stage: 'preprocessing', config: { input_path: dataset.path }, label: 'Preprocess' }
  : { stage: 'training', config: { model_type: 'graph', dataset_path: dataset.path }, label: 'Train a graph' });

const DatasetPreview = ({ dataset, onOpen, onDelete }) => {
  const [state, setState] = useState({ id: null, details: null, error: null });

  useEffect(() => {
    let cancelled = false;
    apiService.getDatasetDetails(dataset.id)
      .then((details) => { if (!cancelled) setState({ id: dataset.id, details, error: null }); })
      .catch((err) => { if (!cancelled) setState({ id: dataset.id, details: null, error: errText(err) }); });
    return () => { cancelled = true; };
  }, [dataset.id]);

  const loading = state.id !== dataset.id;
  const target = builderTarget(dataset);
  return (
    <Panel
      title={dataset.name}
      actions={(
        <>
          <Tooltip title="Copy path">
            <IconButton size="small" onClick={() => navigator.clipboard?.writeText(dataset.path)}>
              <ContentCopy fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Delete">
            <IconButton size="small" onClick={() => onDelete(dataset)}><DeleteOutline fontSize="small" /></IconButton>
          </Tooltip>
        </>
      )}
    >
      <Typography variant="caption" color="text.secondary" component="div" sx={{ wordBreak: 'break-all', mb: 1 }}>
        {dataset.path}
      </Typography>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 2 }}>
        <Chip size="small" label={KIND_LABEL[dataset.kind] || dataset.kind} />
        <Typography variant="body2" color="text.secondary">
          Uploaded {formatTime(dataset.created_at * 1000)}
        </Typography>
        <Box sx={{ flexGrow: 1 }} />
        <Button size="small" variant="contained" startIcon={<PlayArrow />} onClick={() => onOpen(dataset)}>
          {target.label}
        </Button>
      </Stack>
      {loading && <CircularProgress size={20} />}
      {!loading && state.error && <Alert severity="warning">{state.error}</Alert>}
      {!loading && state.details && <FileDetails details={state.details} />}
    </Panel>
  );
};

export default function Datasets() {
  const navigate = useNavigate();
  const input = useRef(null);
  const [datasets, setDatasets] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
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

  const selected = datasets.find((d) => d.id === selectedId) || datasets[0] || null;

  const upload = async (files) => {
    for (const file of Array.from(files || [])) {
      setProgress(0);
      try {
        const meta = await apiService.uploadDataset(file, setProgress);
        setSelectedId(meta.id);
        setMessage({ severity: 'success', text: `Uploaded ${meta.name} (${KIND_LABEL[meta.kind] || meta.kind}, ${formatBytes(meta.size_bytes)})` });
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
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <input ref={input} type="file" accept={ACCEPT} multiple hidden
               onChange={(e) => { upload(e.target.files); e.target.value = ''; }} />
        <Button variant="contained" startIcon={<CloudUpload />} disabled={progress !== null}
                onClick={() => input.current?.click()}>
          Upload
        </Button>
      </ToolbarActions>

      {message && (
        <Alert severity={message.severity} onClose={() => setMessage(null)}>{message.text}</Alert>
      )}

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 3fr) minmax(0, 2fr)' } }}>
        <Panel
          title={`Datasets${datasets.length ? ` (${datasets.length})` : ''}`}
          bodySx={{ px: 0, pb: 0 }}
          sx={{ borderColor: dragging ? 'primary.main' : undefined, borderStyle: dragging ? 'dashed' : undefined }}
        >
          <Box
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => { e.preventDefault(); setDragging(false); upload(e.dataTransfer.files); }}
            aria-label="Dataset list; drop files here to upload"
          >
            {progress !== null && (
              <LinearProgress variant={progress > 0 ? 'determinate' : 'indeterminate'} value={Math.round((progress || 0) * 100)} />
            )}
            {loading ? <LinearProgress /> : datasets.length === 0 ? (
              <Box sx={{ px: 2, py: 5, textAlign: 'center' }}>
                <CloudUpload color="action" />
                <Typography variant="body2" sx={{ mt: 1 }}>No datasets yet. Drop files here or use Upload.</Typography>
                <Typography variant="caption" color="text.secondary">
                  CSV, Parquet, JSONL, JSON or text, or a ZIP (an image folder has one sub-folder per class).
                </Typography>
              </Box>
            ) : (
              <Table size="small" aria-label="Datasets">
                <TableHead>
                  <TableRow>
                    <TableCell>Name</TableCell>
                    <TableCell>Kind</TableCell>
                    <TableCell align="right">Size</TableCell>
                    <TableCell align="right">Files</TableCell>
                    <TableCell>Uploaded</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {datasets.map((d) => (
                    <TableRow key={d.id} hover selected={selected?.id === d.id} onClick={() => setSelectedId(d.id)}
                              sx={{ cursor: 'pointer' }}>
                      <TableCell sx={{ maxWidth: 260, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                        {d.name}
                      </TableCell>
                      <TableCell>{KIND_LABEL[d.kind] || d.kind}</TableCell>
                      <TableCell align="right">{formatBytes(d.size_bytes)}</TableCell>
                      <TableCell align="right">{d.files.toLocaleString()}</TableCell>
                      <TableCell sx={{ whiteSpace: 'nowrap' }}>{formatTime(d.created_at * 1000)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </Box>
        </Panel>

        {selected && <DatasetPreview key={selected.id} dataset={selected} onOpen={openInBuilder} onDelete={remove} />}
      </Box>
      <Typography variant="caption" color="text.secondary">
        Drop files on the list to upload. The server limits uploads to MAX_UPLOAD_MB (1024 MB by default).
      </Typography>
    </Box>
  );
}
