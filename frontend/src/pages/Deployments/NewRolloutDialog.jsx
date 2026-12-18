// "New rollout…": pick a candidate version of the deployed model and a strategy; the backend fills in its default
// stage plan and guardrails (POST .../rollouts).
import { useCallback, useState } from 'react';
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, TextField } from '@mui/material';
import { useRequest } from '../../hooks/useRequest';
import { actionNotice, errorText } from '../../utils/plannedAction';
import { keyLabel } from '../../utils/metricFormat';
import { getDeployment, getModel, startRollout } from './api';

// RolloutCreate.strategy in the API contract; no endpoint lists strategies yet (reported as a contract gap).
const STRATEGIES = ['canary', 'ab', 'blue_green'];

export default function NewRolloutDialog({ deploymentId, open, onClose }) {
  const [candidate, setCandidate] = useState('');
  const [strategy, setStrategy] = useState(STRATEGIES[0]);
  const [notice, setNotice] = useState(null);
  const loader = useCallback(async () => {
    if (!open) return null;
    const dep = await getDeployment(deploymentId);
    const model = dep.summary.model_name ? await getModel(dep.summary.model_name) : null;
    return { current: dep.summary.model_version, versions: model?.versions || [] };
  }, [open, deploymentId]);
  const { data, error } = useRequest(loader);
  const choices = (data?.versions || []).filter((v) => v.version !== data.current);

  const start = async () => {
    try {
      const result = await startRollout(deploymentId, { candidate_version: Number(candidate), strategy });
      setNotice(actionNotice(result, 'Rollout started.'));
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle sx={{ fontSize: 15 }}>New rollout</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {(error || notice) && <Alert severity={error ? 'error' : notice.severity}>{error || notice.text}</Alert>}
          <TextField select size="small" label="Candidate version" value={candidate} onChange={(e) => setCandidate(e.target.value)}
                     helperText={data && !choices.length ? 'The model has no other registered version.' : `Replaces v${data?.current ?? '?'}`}>
            {choices.map((v) => <MenuItem key={v.version} value={v.version}>v{v.version}{v.description ? ` · ${v.description}` : ''}</MenuItem>)}
          </TextField>
          <TextField select size="small" label="Strategy" value={strategy} onChange={(e) => setStrategy(e.target.value)}>
            {STRATEGIES.map((s) => <MenuItem key={s} value={s}>{keyLabel(s)}</MenuItem>)}
          </TextField>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
        <Button variant="contained" disabled={!candidate} onClick={start}>Start Rollout</Button>
      </DialogActions>
    </Dialog>
  );
}
