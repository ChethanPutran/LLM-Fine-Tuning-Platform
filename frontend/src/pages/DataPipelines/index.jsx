// The project's data pipelines (d21 "DataPipeline"): each turns a source into a dataset. A row opens its editor.
import { useEffect, useState } from 'react';
import { Alert, Box, Button, LinearProgress, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { Add as AddIcon } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import { isPreview } from '../../services/contractPreview.js';
import { errorText, outcomeNotice, runAction } from '../../utils/plannedActions';
import { formatTime } from '../../utils/format';
import { createDataPipeline, listDataPipelines } from './api';

export default function DataPipelines() {
  const navigate = useNavigate();
  const [state, setState] = useState({ loading: true, items: [], preview: false, error: null });
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listDataPipelines()
      .then((items) => { if (!cancelled) setState({ loading: false, items: Array.isArray(items) ? items : [], preview: isPreview(items), error: null }); })
      .catch((e) => { if (!cancelled) setState({ loading: false, items: [], preview: false, error: errorText(e) }); });
    return () => { cancelled = true; };
  }, []);

  const create = async () => {
    const name = window.prompt('Name of the new data pipeline');
    if (!name?.trim()) return;
    const outcome = await runAction(() => createDataPipeline(name.trim()));
    if (outcome.data) navigate(`/data-pipelines/${encodeURIComponent(outcome.data.id)}`);
    else setNotice(outcomeNotice(outcome));
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1200 }}>
      <ToolbarActions>
        <PreviewBadge show={state.preview} />
        <Button variant="contained" startIcon={<AddIcon />} onClick={create}>New data pipeline</Button>
      </ToolbarActions>
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}
      {state.error && <Alert severity="error">{state.error}</Alert>}
      <Panel title="Data pipelines" bodySx={{ px: 0, pb: 0.5 }}>
        {state.loading && <LinearProgress />}
        {!state.loading && state.items.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1.5 }}>
            No data pipelines yet. A data pipeline cleans, splits and augments a source into a new dataset.
          </Typography>
        ) : (
          <Table size="small" aria-label="Data pipelines">
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Writes dataset</TableCell>
                <TableCell align="right">Revision</TableCell>
                <TableCell>Updated</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {state.items.map((p) => (
                <TableRow key={p.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/data-pipelines/${encodeURIComponent(p.id)}`)}>
                  <TableCell sx={{ fontWeight: 600 }}>{p.name}</TableCell>
                  <TableCell>{p.output_dataset_name}</TableCell>
                  <TableCell align="right">{p.revision}</TableCell>
                  <TableCell sx={{ whiteSpace: 'nowrap' }}>{formatTime(p.updated_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Panel>
    </Box>
  );
}
