// All wrong predictions of a report, most confident first, a page at a time (GET .../mistakes).
import { useCallback, useState } from 'react';
import {
  Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Table, TableBody, TableCell, TableHead, TableRow,
} from '@mui/material';
import { useRequest } from '../../hooks/useRequest';
import { listMistakes } from './api';
import SampleThumb from './SampleThumb';

export default function MistakesDialog({ reportId, total, open, onClose }) {
  const [cursor, setCursor] = useState(null);
  const loader = useCallback(() => (open ? listMistakes(reportId, cursor ? { cursor } : {}) : Promise.resolve(null)),
    [open, reportId, cursor]);
  const { data, error } = useRequest(loader);
  const rows = data?.items || [];
  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle sx={{ fontSize: 15 }}>Mistakes ({total})</DialogTitle>
      <DialogContent dividers>
        {error && <Alert severity="error">{error}</Alert>}
        <Table size="small" aria-label="Mistakes">
          <TableHead>
            <TableRow>
              <TableCell />
              <TableCell>File</TableCell>
              <TableCell>True class</TableCell>
              <TableCell>Predicted</TableCell>
              <TableCell align="right">Confidence</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((m) => (
              <TableRow key={m.sample_id}>
                <TableCell sx={{ width: 64 }}><SampleThumb url={m.image_url} alt={m.file || m.sample_id} size={48} /></TableCell>
                <TableCell sx={{ wordBreak: 'break-all' }}>{m.file || m.sample_id}</TableCell>
                <TableCell>{m.true_class}</TableCell>
                <TableCell>{m.predicted_class}</TableCell>
                <TableCell align="right">{m.confidence.toFixed(2)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </DialogContent>
      <DialogActions>
        {cursor && <Button onClick={() => setCursor(null)}>First page</Button>}
        <Button disabled={!data?.next_cursor} onClick={() => setCursor(data.next_cursor)}>Next page</Button>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
}
