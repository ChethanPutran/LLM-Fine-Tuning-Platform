// The labeling workspace of one task: the current item, class buttons with their keys, the queue (ordered by model
// uncertainty), the model's suggestion and the labelers' agreement. Keys: a class key picks it, Enter submits, S skips,
// Cmd/Ctrl+Z removes the annotation just submitted.
import { useEffect, useState } from 'react';
import { Alert, Box, Button, ButtonBase, LinearProgress, Paper, Tooltip, Typography } from '@mui/material';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import ActionNotice from '../../components/ui/ActionNotice';
import MeterRow from '../../components/ui/MeterRow';
import ScreenHeader from '../../components/ui/ScreenHeader';
import useApiData from '../../hooks/useApiData';
import usePlannedAction from '../../hooks/usePlannedAction';
import { isPreview } from '../../services/contractPreview';
import { apiUrl } from '../../utils/apiUrl';
import {
  deleteAnnotation, exportAnnotations, getItem, getQueue, getTask, saveVersion, skipItem, submitAnnotation,
} from './api';
import DisagreementsDialog from './DisagreementsDialog';
import ImageStage from './ImageStage';
import SaveVersionDialog from './SaveVersionDialog';
import SidePanel from './SidePanel';

const QUEUE_ORDER = { uncertainty: 'queue ordered by model uncertainty', random: 'queue in random order', sequential: 'queue in dataset order' };
const QUEUE_STATE = { labelled: 'Labelled', current: 'Current item', pending: 'Next', skipped: 'Skipped' };

export default function Workspace({ taskId }) {
  const task = useApiData(() => getTask(taskId), `task|${taskId}`);
  const queue = useApiData(() => getQueue(taskId), `queue|${taskId}`);
  const queueItems = queue.data?.items || [];
  const [picked, setPicked] = useState(null);
  const itemId = picked || queueItems.find((q) => q.state === 'current')?.item_id || queueItems[0]?.item_id;
  const item = useApiData(() => itemId && getItem(taskId, itemId), `item|${taskId}|${itemId}`);
  const [choice, setChoice] = useState({ item: null, label: null });
  const label = choice.item === itemId ? choice.label : item.data?.suggestion?.label || null;
  const [lastAnnotation, setLastAnnotation] = useState(null);
  const [dialog, setDialog] = useState(null);
  const [formatChoice, setFormat] = useState(null);
  const action = usePlannedAction();

  const t = task.data;
  const exportFormat = formatChoice || t?.export_formats?.[0]?.value || '';
  const preview = [task, queue, item].some((r) => isPreview(r.data));

  const submit = async () => {
    if (!itemId || !label) return;
    const created = await action.run(() => submitAnnotation(taskId, itemId, { label, boxes: [] }), `Labelled ${item.data?.file_name} as ${label}.`);
    if (created) { setLastAnnotation(created); queue.reload(); task.reload(); setPicked(null); }
  };
  const skip = async () => {
    if (!itemId) return;
    const done = await action.run(() => skipItem(taskId, itemId), 'Skipped; it moves to the end of your queue.');
    if (done) { queue.reload(); setPicked(null); }
  };
  const undo = async () => {
    if (!lastAnnotation) return;
    const done = await action.run(() => deleteAnnotation(taskId, lastAnnotation.id), 'Removed your last label.');
    if (done) { setLastAnnotation(null); setPicked(lastAnnotation.item_id); queue.reload(); task.reload(); }
  };

  useEffect(() => {
    const onKey = (e) => {
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName) || dialog) return;
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'z') { e.preventDefault(); undo(); return; }
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const cls = t?.classes.find((c) => c.key === e.key);
      if (cls) setChoice({ item: itemId, label: cls.name });
      else if (e.key === 'Enter') submit();
      else if (e.key.toLowerCase() === 's') skip();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  });

  if (task.error) return <Alert severity="error">{task.error}</Alert>;
  if (!t) return <LinearProgress />;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, maxWidth: 1500 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        <Box sx={{ width: 150 }}><MeterRow label={null} value={t.labelled / (t.total || 1)} /></Box>
        <Typography sx={{ fontSize: 12 }}>{t.labelled.toLocaleString()} / {t.total.toLocaleString()} labelled</Typography>
        <Button variant="outlined" size="small" disabled={action.busy || !itemId} onClick={skip}>Skip</Button>
        <Button variant="contained" size="small" disabled={action.busy || !label} onClick={submit}>Submit ↵</Button>
      </ToolbarActions>

      <ScreenHeader
        back={{ to: '/labeling', label: 'Labeling' }}
        title={`Label: ${t.name}`}
        subtitle={`Task: ${t.task_label} · ${t.labelers.length} labeler${t.labelers.length === 1 ? '' : 's'} · ${QUEUE_ORDER[t.queue_order] || t.queue_order}`}
      />
      <ActionNotice notice={action.notice} onClose={action.clear} />

      <Box sx={{ display: 'flex', gap: 2, alignItems: 'stretch' }}>
        <Box sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
          {item.error && <Alert severity="warning">{item.error}</Alert>}
          <ImageStage item={item.data} />
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
            {t.classes.map((c) => {
              const on = c.name === label;
              return (
                <ButtonBase
                  key={c.name}
                  onClick={() => setChoice({ item: itemId, label: c.name })}
                  aria-pressed={on}
                  sx={{
                    flex: '1 1 120px', justifyContent: 'flex-start', gap: 1, px: 1.25, py: 1, borderRadius: '8px', fontSize: 13,
                    border: on ? 2 : 1, borderColor: on ? 'primary.main' : 'divider', bgcolor: on ? 'action.selected' : 'background.paper',
                  }}
                >
                  <Box component="span" sx={{ width: 20, height: 20, borderRadius: '5px', border: 1, borderColor: 'divider', fontSize: 11, fontWeight: 600, display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}>
                    {c.key}
                  </Box>
                  <Box component="span" sx={{ fontWeight: on ? 600 : 400 }}>{c.name}</Box>
                </ButtonBase>
              );
            })}
          </Box>
          <Paper variant="outlined" sx={{ display: 'flex', gap: 0.75, alignItems: 'center', p: 1, borderRadius: '10px', overflowX: 'auto' }}>
            <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', mr: 0.75 }}>Queue</Typography>
            {queueItems.map((q) => (
              <Tooltip key={q.item_id} title={`#${q.position.toLocaleString()} · ${QUEUE_STATE[q.state]}${q.model_confidence != null ? ` · model confidence ${q.model_confidence.toFixed(2)}` : ''}`}>
                <ButtonBase
                  onClick={() => setPicked(q.item_id)}
                  sx={{
                    width: 52, height: 40, flexShrink: 0, borderRadius: '5px', bgcolor: 'action.hover', overflow: 'hidden',
                    outline: q.item_id === itemId ? 2 : 0, outlineStyle: 'solid', outlineColor: 'primary.main', outlineOffset: 1,
                    opacity: q.state === 'labelled' ? 0.55 : 1,
                  }}
                >
                  <Box component="img" src={apiUrl(q.thumbnail_url)} alt="" onError={(e) => { e.currentTarget.style.visibility = 'hidden'; }}
                       sx={{ width: '100%', height: '100%', objectFit: 'cover' }} />
                </ButtonBase>
              </Tooltip>
            ))}
          </Paper>
        </Box>
        <SidePanel
          task={t}
          item={item.data}
          busy={action.busy}
          exportFormat={exportFormat}
          onExportFormat={setFormat}
          onExport={() => action.run(() => exportAnnotations(taskId, exportFormat), 'Export downloaded.')}
          onSave={() => setDialog('save')}
          onDisagreements={() => setDialog('disagreements')}
        />
      </Box>
      {dialog === 'save' && (
        <SaveVersionDialog
          task={t}
          onClose={() => setDialog(null)}
          onSave={async (body) => {
            setDialog(null);
            await action.run(() => saveVersion(taskId, body), (res) => `Saving the labels as a new dataset version (job ${res.job_id}).`);
          }}
        />
      )}
      {dialog === 'disagreements' && (
        <DisagreementsDialog taskId={taskId} onClose={() => setDialog(null)} onOpen={(id) => { setPicked(id); setDialog(null); }} />
      )}
    </Box>
  );
}
