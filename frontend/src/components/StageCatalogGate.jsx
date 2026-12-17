import { useEffect, useState } from 'react';
import { Box, Button, CircularProgress, Paper, Typography } from '@mui/material';
import { loadStageDefinitions } from '../constants/pipelineStages';

/**
 * Renders its children only once the stage catalog has been loaded from the
 * backend.  If the backend cannot be reached it shows a retry screen rather
 * than an empty page.
 */
export default function StageCatalogGate({ children }) {
  const [state, setState] = useState({ status: 'loading', error: null });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    loadStageDefinitions({ force: attempt > 0 })
      .then(() => !cancelled && setState({ status: 'ready', error: null }))
      .catch((err) => !cancelled && setState({
        status: 'error',
        error: err?.detail || err?.message || String(err),
      }));
    return () => { cancelled = true; };
  }, [attempt]);

  if (state.status === 'ready') return children;

  const retry = () => {
    setState({ status: 'loading', error: null });
    setAttempt((n) => n + 1);
  };

  return (
    <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', p: 3 }}>
      {state.status === 'loading' ? (
        <Box sx={{ textAlign: 'center' }}>
          <CircularProgress />
          <Typography sx={{ mt: 2 }} color="text.secondary">
            Loading pipeline stages from the backend…
          </Typography>
        </Box>
      ) : (
        <Paper sx={{ p: 4, maxWidth: 520 }}>
          <Typography variant="h6" gutterBottom>Backend unreachable</Typography>
          <Typography color="text.secondary" sx={{ mb: 1 }}>
            The pipeline stage catalog could not be loaded. Check that the
            backend is running, then retry.
          </Typography>
          <Typography variant="body2" sx={{ mb: 3, fontFamily: 'monospace' }}>
            {typeof state.error === 'string' ? state.error : JSON.stringify(state.error)}
          </Typography>
          <Button variant="contained" onClick={retry}>Retry</Button>
        </Paper>
      )}
    </Box>
  );
}
