import { useEffect, useState } from 'react';
import { Box, Button, CircularProgress, Paper, TextField, Typography } from '@mui/material';
import { loadStageDefinitions } from '../constants/pipelineStages';
import { AUTH_REQUIRED_EVENT, getToken, setToken } from '../services/auth.js';

/**
 * Renders its children only once the stage catalog has been loaded from the
 * backend.  If the backend cannot be reached it shows a retry screen rather
 * than an empty page; if it asks for an API token (401) it asks for one.
 */
export default function StageCatalogGate({ children }) {
  const [state, setState] = useState({ status: 'loading', error: null });
  const [attempt, setAttempt] = useState(0);
  const [draft, setDraft] = useState('');

  useEffect(() => {
    let cancelled = false;
    loadStageDefinitions({ force: attempt > 0 })
      .then(() => !cancelled && setState({ status: 'ready', error: null }))
      .catch((err) => !cancelled && setState(
        err?.httpStatus === 401
          ? { status: 'auth', error: getToken() ? 'The saved token was not accepted.' : null }
          : { status: 'error', error: err?.detail || err?.message || String(err) },
      ));
    return () => { cancelled = true; };
  }, [attempt]);

  // A token can stop working while the app is open (revoked or changed on the server).
  useEffect(() => {
    const onAuthRequired = () => setState({ status: 'auth', error: 'The API asked for a valid token.' });
    window.addEventListener(AUTH_REQUIRED_EVENT, onAuthRequired);
    return () => window.removeEventListener(AUTH_REQUIRED_EVENT, onAuthRequired);
  }, []);

  if (state.status === 'ready') return children;

  const retry = () => {
    setState({ status: 'loading', error: null });
    setAttempt((n) => n + 1);
  };

  const submitToken = (e) => {
    e.preventDefault();
    setToken(draft.trim());
    setDraft('');
    retry();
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
      ) : state.status === 'auth' ? (
        <Paper component="form" onSubmit={submitToken} sx={{ p: 4, maxWidth: 520, width: '100%' }}>
          <Typography variant="h6" gutterBottom>API token required</Typography>
          <Typography color="text.secondary" sx={{ mb: 2 }}>
            This backend only answers requests that carry an API token. Ask its administrator for one
            (created with <code>python -m backend.core.auth</code>). It is stored in this browser only.
          </Typography>
          {state.error && (
            <Typography variant="body2" color="error" sx={{ mb: 2 }}>{state.error}</Typography>
          )}
          <TextField
            label="API token"
            type="password"
            autoComplete="off"
            fullWidth
            autoFocus
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            sx={{ mb: 2 }}
          />
          <Button type="submit" variant="contained" disabled={!draft.trim()}>Use token</Button>
        </Paper>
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
