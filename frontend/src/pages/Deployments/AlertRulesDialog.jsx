// "Alert Rules…": the deployment's alert rules; thresholds, duration and on/off are edited in place and saved as a
// whole (PUT .../alert-rules). Defaults come from the backend.
import { useCallback, useState } from 'react';
import {
  Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Switch, Table, TableBody, TableCell,
  TableHead, TableRow, TextField,
} from '@mui/material';
import { useRequest } from '../../hooks/useRequest';
import { actionNotice, errorText } from '../../utils/plannedAction';
import { keyLabel } from '../../utils/metricFormat';
import { getAlertRules, saveAlertRules } from './api';

function RulesEditor({ deploymentId, initial, onClose }) {
  const [rules, setRules] = useState(initial);
  const [notice, setNotice] = useState(null);
  const set = (i, patch) => setRules((all) => all.map((r, k) => (k === i ? { ...r, ...patch } : r)));
  const save = async () => {
    try {
      setNotice(actionNotice(await saveAlertRules(deploymentId, rules), 'Alert rules saved.'));
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
    }
  };
  const small = { '& .MuiInputBase-input': { py: 0.5, fontSize: 12 } };
  return (
    <>
      <DialogContent dividers>
        {notice && <Alert severity={notice.severity} sx={{ mb: 1.5 }}>{notice.text}</Alert>}
        <Table size="small" aria-label="Alert rules">
          <TableHead>
            <TableRow>
              <TableCell>Metric</TableCell>
              <TableCell>Input</TableCell>
              <TableCell>Threshold</TableCell>
              <TableCell>For (min)</TableCell>
              <TableCell>Severity</TableCell>
              <TableCell>On</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rules.map((r, i) => (
              <TableRow key={r.rule_id || i}>
                <TableCell>{keyLabel(r.metric)}</TableCell>
                <TableCell>{r.feature || 'any'}</TableCell>
                <TableCell>
                  <TextField size="small" type="number" value={r.threshold} sx={{ width: 90, ...small }}
                             onChange={(e) => set(i, { threshold: Number(e.target.value) })} />
                </TableCell>
                <TableCell>
                  <TextField size="small" type="number" value={r.for_minutes} sx={{ width: 70, ...small }}
                             onChange={(e) => set(i, { for_minutes: Number(e.target.value) })} />
                </TableCell>
                <TableCell>{keyLabel(r.severity)}</TableCell>
                <TableCell><Switch size="small" checked={r.enabled} onChange={(e) => set(i, { enabled: e.target.checked })} /></TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
        <Button variant="contained" onClick={save}>Save</Button>
      </DialogActions>
    </>
  );
}

export default function AlertRulesDialog({ deploymentId, open, onClose }) {
  const loader = useCallback(() => (open ? getAlertRules(deploymentId) : Promise.resolve(null)), [open, deploymentId]);
  const { data, error } = useRequest(loader);
  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle sx={{ fontSize: 15 }}>Alert rules</DialogTitle>
      {error && <DialogContent><Alert severity="error">{error}</Alert></DialogContent>}
      {data && <RulesEditor key={data.length} deploymentId={deploymentId} initial={data} onClose={onClose} />}
    </Dialog>
  );
}
