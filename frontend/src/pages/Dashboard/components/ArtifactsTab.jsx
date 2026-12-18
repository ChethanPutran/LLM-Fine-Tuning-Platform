// Everything the project's runs produced: datasets, tokenizers, models, predictions, reports and endpoints.
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert, Box, Button, Card, CardContent, Chip, CircularProgress, Drawer, IconButton, InputAdornment,
  Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Tooltip, Typography,
} from '@mui/material';
import {
  AccountTree as LineageIcon,
  ContentCopy as CopyIcon,
  Download as DownloadIcon,
  InfoOutlined as DetailsIcon,
  OpenInNew as OpenIcon,
  Refresh as RefreshIcon,
  Search as SearchIcon,
} from '@mui/icons-material';
import { apiService } from '../../../services/api';
import { LineageDialog } from './LineageDialog';
import { formatTime } from '../../../utils/format';

// Display names for the artifact categories the backend reports; unknown ones show as they come.
const CATEGORY_LABELS = {
  data: 'Datasets',
  tokenizer: 'Tokenizers',
  model: 'Models',
  checkpoint: 'Checkpoints',
  predictions: 'Predictions',
  report: 'Reports',
  endpoint: 'Endpoints',
  model_graph: 'Graph packages',
};
const CATEGORY_COLOR = {
  data: 'info', tokenizer: 'secondary', model: 'primary', predictions: 'success', report: 'default',
  endpoint: 'warning', model_graph: 'primary', checkpoint: 'default',
};

const baseName = (uri) => {
  const trimmed = uri.replace(/[\\/]+$/, '');
  return trimmed.split(/[\\/]/).pop() || uri;
};

// Run outputs are numbered folders (data/processed/3); the parent says what the number is.
const displayName = (uri) => {
  if (/^[a-z]+:\/\//i.test(uri) && !uri.startsWith('s3://')) return uri.replace(/^[a-z]+:\/\//i, '');
  const parts = uri.replace(/[\\/]+$/, '').split(/[\\/]/).filter(Boolean);
  return parts.slice(-2).join('/') || uri;
};

const formatBytes = (n) => {
  if (n == null) return '';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let value = n;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value.toFixed(unit === 0 ? 0 : 1)} ${units[unit]}`;
};


const errorMessage = async (err) => {
  const data = err?.response?.data ?? err;
  if (data instanceof Blob) {
    const body = await data.text();
    try {
      return JSON.parse(body).detail || body;
    } catch {
      return body;
    }
  }
  return data?.detail || err?.message || String(err);
};

const ArtifactDetails = ({ artifact, onClose }) => {
  const [state, setState] = useState({ loading: true, details: null, error: null });

  useEffect(() => {
    if (!artifact) return undefined;
    let cancelled = false;
    apiService.getArtifactDetails(artifact.uri)
      .then((details) => { if (!cancelled) setState({ loading: false, details, error: null }); })
      .catch(async (err) => {
        const error = await errorMessage(err);
        if (!cancelled) setState({ loading: false, details: null, error });
      });
    return () => { cancelled = true; };
  }, [artifact]);

  const { loading, details, error } = state;
  return (
    <Box sx={{ width: { xs: '100vw', sm: 520 }, p: 2 }} role="region" aria-label="Artifact details">
      <Typography variant="h6" sx={{ wordBreak: 'break-all' }}>{displayName(artifact.uri)}</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ wordBreak: 'break-all', mb: 1 }}>
        {artifact.uri}
      </Typography>
      <Typography variant="body2" sx={{ mb: 2 }}>
        From step {artifact.step_name || artifact.node_id}
        {' '}of {artifact.pipeline_name || artifact.execution_id}, {formatTime(artifact.started_at)}
      </Typography>
      {loading && <CircularProgress size={24} />}
      {error && <Alert severity="warning">{error}</Alert>}
      {details && !details.exists && <Alert severity="warning">The files are no longer on disk.</Alert>}
      {details?.exists && (
        <>
          <Typography variant="subtitle2">
            {details.is_dir ? `${details.file_count} ${details.file_count === 1 ? 'file' : 'files'}, ` : ''}{formatBytes(details.size_bytes)}
          </Typography>
          {details.preview && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2">First records of {details.preview.file}</Typography>
              <Box
                component="pre"
                sx={{
                  bgcolor: 'action.hover', p: 1, borderRadius: 1, fontSize: 12, overflowX: 'auto',
                  whiteSpace: 'pre-wrap', wordBreak: 'break-all', maxHeight: 260,
                }}
              >
                {details.preview.lines.join('\n')}
                {details.preview.truncated ? '\n…' : ''}
              </Box>
            </Box>
          )}
          {details.is_dir && details.files.length > 0 && (
            <Box sx={{ mt: 2 }}>
              <Typography variant="subtitle2">Files</Typography>
              <Table size="small">
                <TableBody>
                  {details.files.map((f) => (
                    <TableRow key={f.path}>
                      <TableCell sx={{ wordBreak: 'break-all' }}>{f.path}</TableCell>
                      <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>{formatBytes(f.size_bytes)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
              {details.files_truncated && (
                <Typography variant="caption" color="text.secondary">Only the first {details.files.length} files are listed.</Typography>
              )}
            </Box>
          )}
        </>
      )}
      <Box sx={{ mt: 2 }}>
        <Button onClick={onClose}>Close</Button>
      </Box>
    </Box>
  );
};

export const ArtifactsTab = () => {
  const [artifacts, setArtifacts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [category, setCategory] = useState('all');
  const [query, setQuery] = useState('');
  const [detailsOf, setDetailsOf] = useState(null);
  const [lineageOf, setLineageOf] = useState(null);
  const [notice, setNotice] = useState(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiService.listArtifacts();
      setArtifacts(data?.artifacts || []);
      setError(null);
    } catch (err) {
      setError(await errorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const counts = useMemo(() => {
    const c = {};
    artifacts.forEach((a) => { c[a.category] = (c[a.category] || 0) + 1; });
    return c;
  }, [artifacts]);

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    return artifacts.filter((a) => (category === 'all' || a.category === category) && (
      !q || [a.uri, a.step_name, a.pipeline_name, a.node_id].some((v) => v && v.toLowerCase().includes(q))
    ));
  }, [artifacts, category, query]);

  const download = async (artifact) => {
    try {
      const blob = await apiService.downloadArtifact(artifact.uri);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      // A folder comes as a zip: name it after the folder and its parent (processed-3.zip).
      link.download = blob.type === 'application/zip'
        ? `${displayName(artifact.uri).replace(/\//g, '-')}.zip`
        : baseName(artifact.uri);
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setNotice({ severity: 'error', text: `Download failed: ${await errorMessage(err)}` });
    }
  };

  const copy = async (uri) => {
    try {
      await navigator.clipboard.writeText(uri);
      setNotice({ severity: 'success', text: 'Path copied' });
    } catch {
      setNotice({ severity: 'warning', text: uri });
    }
  };

  const categories = Object.keys(counts).sort(
    (a, b) => Object.keys(CATEGORY_LABELS).indexOf(a) - Object.keys(CATEGORY_LABELS).indexOf(b),
  );

  return (
    <Card>
      <CardContent>
        <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 2 }}>
          <Typography variant="h6" sx={{ flexGrow: 1 }}>Artifacts</Typography>
          <TextField
            size="small"
            placeholder="Search path, step or pipeline"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            slotProps={{ input: { startAdornment: <InputAdornment position="start"><SearchIcon fontSize="small" /></InputAdornment> } }}
          />
          <Tooltip title="Refresh">
            <IconButton onClick={load} aria-label="Refresh artifacts"><RefreshIcon /></IconButton>
          </Tooltip>
        </Stack>

        <Stack direction="row" spacing={1} useFlexGap flexWrap="wrap" sx={{ mb: 2 }}>
          <Chip
            label={`All (${artifacts.length})`}
            color={category === 'all' ? 'primary' : 'default'}
            variant={category === 'all' ? 'filled' : 'outlined'}
            onClick={() => setCategory('all')}
          />
          {categories.map((c) => (
            <Chip
              key={c}
              label={`${CATEGORY_LABELS[c] || c} (${counts[c]})`}
              color={category === c ? 'primary' : 'default'}
              variant={category === c ? 'filled' : 'outlined'}
              onClick={() => setCategory(c)}
            />
          ))}
        </Stack>

        {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)} sx={{ mb: 2 }}>{notice.text}</Alert>}
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
        {loading && <CircularProgress size={24} />}
        {!loading && !error && shown.length === 0 && (
          <Typography color="text.disabled" textAlign="center" py={4}>
            {artifacts.length === 0
              ? 'No artifacts yet. Datasets, tokenizers and models appear here once a pipeline step finishes.'
              : 'No artifact matches the filter.'}
          </Typography>
        )}
        {shown.length > 0 && (
          <Box sx={{ overflowX: 'auto' }}>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell>Type</TableCell>
                  <TableCell>Name</TableCell>
                  <TableCell>Produced by</TableCell>
                  <TableCell>When</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {shown.map((a) => {
                  const local = a.location === 'local';
                  return (
                    <TableRow key={`${a.execution_id}:${a.node_id}:${a.kind}:${a.uri}`} hover>
                      <TableCell>
                        <Chip size="small" label={CATEGORY_LABELS[a.category] || a.category} color={CATEGORY_COLOR[a.category] || 'default'} />
                      </TableCell>
                      <TableCell sx={{ maxWidth: 420 }}>
                        <Typography variant="body2" fontWeight={500} sx={{ wordBreak: 'break-all' }}>{displayName(a.uri)}</Typography>
                        <Typography variant="caption" color="text.secondary" sx={{ wordBreak: 'break-all' }}>
                          {a.uri}{a.location === 's3' ? ' (object-store copy)' : ''}
                        </Typography>
                      </TableCell>
                      <TableCell>
                        <Typography variant="body2">{a.step_name || a.node_id}</Typography>
                        <Typography variant="caption" color="text.secondary">{a.pipeline_name || a.execution_id}</Typography>
                      </TableCell>
                      <TableCell sx={{ whiteSpace: 'nowrap' }}>{formatTime(a.started_at)}</TableCell>
                      <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                        {local && (
                          <Tooltip title="Details">
                            <IconButton size="small" aria-label="Details" onClick={() => setDetailsOf(a)}><DetailsIcon fontSize="small" /></IconButton>
                          </Tooltip>
                        )}
                        {local && (
                          <Tooltip title="Download">
                            <IconButton size="small" aria-label="Download" onClick={() => download(a)}><DownloadIcon fontSize="small" /></IconButton>
                          </Tooltip>
                        )}
                        {a.location === 'url' && (
                          <Tooltip title="Open">
                            <IconButton size="small" aria-label="Open" component="a" href={a.uri} target="_blank" rel="noopener noreferrer">
                              <OpenIcon fontSize="small" />
                            </IconButton>
                          </Tooltip>
                        )}
                        <Tooltip title="Lineage">
                          <IconButton size="small" aria-label="Lineage" onClick={() => setLineageOf(a.uri)}><LineageIcon fontSize="small" /></IconButton>
                        </Tooltip>
                        <Tooltip title="Copy path">
                          <IconButton size="small" aria-label="Copy path" onClick={() => copy(a.uri)}><CopyIcon fontSize="small" /></IconButton>
                        </Tooltip>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
          </Box>
        )}
      </CardContent>
      <Drawer
        anchor="right"
        open={Boolean(detailsOf)}
        onClose={() => setDetailsOf(null)}
        sx={{ zIndex: (theme) => theme.zIndex.modal /* above the app header (drawer + 1) */ }}
      >
        {detailsOf && <ArtifactDetails key={detailsOf.uri} artifact={detailsOf} onClose={() => setDetailsOf(null)} />}
      </Drawer>
      <LineageDialog uri={lineageOf} onClose={() => setLineageOf(null)} onNavigate={setLineageOf} />
    </Card>
  );
};
