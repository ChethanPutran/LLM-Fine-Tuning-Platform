// New model wizard (redesign screen "TaskWizard"): modality → task → dataset → a ranked starting architecture →
// head and size, then the graph opens in Model Studio. Modalities, tasks, datasets and templates come from the API.
import { useEffect, useState } from 'react';
import { Alert, Box, Button, Divider, LinearProgress, Paper, Stack, TextField, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import ChoiceCard from '../../components/ui/ChoiceCard.jsx';
import Stepper from '../../components/ui/Stepper.jsx';
import { isPreview } from '../../services/contractPreview.js';
import { formatBytes, formatCount } from '../../utils/format';
import { errorText, PLANNED_ACTION_TEXT } from '../../utils/plannedAction';
import * as api from './api';

const STEPS = ['Modality', 'Task', 'Data', 'Start from', 'Head and size'];

const estimateText = (s) => {
  if (!s || typeof s.parameters !== 'number') return null;
  const memory = s.training_bytes_estimate ?? s.training_bytes;
  return [`${formatCount(s.parameters)} params`, memory ? `~${formatBytes(memory)}` : null].filter(Boolean).join(' · ')
    + (s.batch_example ? ` at batch ${s.batch_example}` : '');
};

const schemaText = (details) => (Array.isArray(details?.schema)
  ? details.schema.map((f) => `${f.name} ${f.dtype} [${(f.shape || []).join(', ')}]`).join(' · ')
  : null);

export default function TaskWizard() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [tasks, setTasks] = useState(null);
  const [datasets, setDatasets] = useState([]);
  const [templates, setTemplates] = useState(null);
  const [details, setDetails] = useState(null);
  const [choice, setChoice] = useState({ modality: null, taskId: null, datasetId: null, templateId: null });
  const [head, setHead] = useState({ numClasses: '', name: '' });
  const [instance, setInstance] = useState(null);
  const [flags, setFlags] = useState({});
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);

  const flag = (key, data) => setFlags((f) => ({ ...f, [key]: isPreview(data) }));

  useEffect(() => {
    let cancelled = false;
    api.listTasks().then((t) => { if (!cancelled) { setTasks(Array.isArray(t) ? t : []); setFlags((f) => ({ ...f, tasks: isPreview(t) })); } })
      .catch((e) => { if (!cancelled) { setTasks([]); setNotice(errorText(e)); } });
    api.listDatasets().then((d) => { if (!cancelled) setDatasets(Array.isArray(d) ? d : []); }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    if (!choice.datasetId) return undefined;
    let cancelled = false;
    api.getDatasetDetails(choice.datasetId).then((d) => { if (!cancelled) setDetails(d); }).catch(() => {});
    return () => { cancelled = true; };
  }, [choice.datasetId]);

  useEffect(() => {
    if (step !== 3) return undefined;
    let cancelled = false;
    api.listTemplates(choice.modality, choice.taskId, choice.datasetId)
      .then((t) => {
        if (cancelled) return;
        const list = Array.isArray(t) ? t : [];
        setTemplates(list);
        setFlags((f) => ({ ...f, templates: isPreview(t) }));
        setChoice((c) => ({ ...c, templateId: c.templateId ?? list[0]?.id ?? null }));
      })
      .catch((e) => { if (!cancelled) { setTemplates([]); setNotice(errorText(e)); } });
    return () => { cancelled = true; };
  }, [step, choice.modality, choice.taskId, choice.datasetId]);

  const modality = tasks?.find((m) => m.modality === choice.modality) || null;
  const task = modality?.tasks.find((t) => t.id === choice.taskId) || null;
  const fitting = modality ? datasets.filter((d) => modality.dataset_kinds.includes(d.kind)) : [];
  const dataset = datasets.find((d) => d.id === choice.datasetId) || null;
  const template = templates?.find((t) => t.id === choice.templateId) || null;

  const body = () => ({
    dataset_id: choice.datasetId,
    task_id: choice.taskId,
    num_classes: head.numClasses === '' ? null : Number(head.numClasses),
    size: null,
    name: head.name.trim() || null,
  });

  const instantiate = async () => {
    const data = await api.instantiate(choice.templateId, body());
    setInstance(data);
    flag('instance', data);
    return data;
  };

  const canContinue = [choice.modality, choice.taskId, choice.datasetId, choice.templateId, true][step];

  const next = async () => {
    setNotice(null);
    if (step < 3) { setStep(step + 1); return; }
    setBusy(true);
    try {
      if (step === 3) {
        await instantiate();
        setStep(4);
        return;
      }
      const built = await instantiate();
      if (isPreview(built)) { setNotice(PLANNED_ACTION_TEXT); return; }
      const saved = await api.saveGraph(built.package);
      navigate(`/studio/models/${encodeURIComponent(saved.id)}`);
    } catch (e) {
      setNotice(errorText(e));
    } finally {
      setBusy(false);
    }
  };

  const chosen = [
    modality && { k: '1 · Modality', v: modality.label },
    task && { k: '2 · Task', v: task.label },
    dataset && step > 2 && { k: '3 · Data', v: dataset.name, d: schemaText(details) || dataset.kind_label },
    template && step > 3 && { k: '4 · Start from', v: template.name },
  ].filter(Boolean);

  const estimate = estimateText(instance?.summary) || estimateText(template);

  return (
    <Box sx={{ display: 'flex', justifyContent: 'center', pt: 2 }}>
      <ToolbarActions><PreviewBadge show={Object.values(flags).some(Boolean)} /></ToolbarActions>
      <Paper variant="outlined" role="dialog" aria-label="New model wizard" sx={{ width: 760, maxWidth: '100%', borderRadius: '14px', overflow: 'hidden', boxShadow: 6 }}>
        <Box sx={{ px: 2.75, pt: 2, pb: 1.5, borderBottom: 1, borderColor: 'divider', display: 'flex', flexDirection: 'column', gap: 1.5 }}>
          <Typography sx={{ fontSize: 15, fontWeight: 700 }}>New model</Typography>
          <Stepper steps={STEPS} active={step} />
        </Box>
        {!tasks && <LinearProgress />}
        <Box sx={{ display: 'flex', minHeight: 300 }}>
          <Box sx={{ flex: '0 0 190px', bgcolor: 'action.hover', borderRight: 1, borderColor: 'divider', p: 2, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
            <Typography variant="overline" color="text.secondary">Chosen so far</Typography>
            {chosen.length === 0 && <Typography variant="caption">Nothing yet.</Typography>}
            {chosen.map((c) => (
              <Box key={c.k}>
                <Typography variant="caption" component="div">{c.k}</Typography>
                <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{c.v}</Typography>
                {c.d && <Typography variant="caption" component="div">{c.d}</Typography>}
              </Box>
            ))}
          </Box>
          <Stack spacing={1} sx={{ flexGrow: 1, p: 2, minWidth: 0 }} role="radiogroup" aria-label={STEPS[step]}>
            {notice && <Alert severity={notice === PLANNED_ACTION_TEXT ? 'info' : 'error'} onClose={() => setNotice(null)}>{notice}</Alert>}
            {step === 0 && (tasks || []).map((m) => (
              <ChoiceCard key={m.modality} title={m.label} description={m.tasks.map((t) => t.label).join(' · ')}
                          selected={choice.modality === m.modality}
                          onSelect={() => setChoice({ modality: m.modality, taskId: null, datasetId: null, templateId: null })} />
            ))}
            {step === 1 && modality?.tasks.map((t) => (
              <ChoiceCard key={t.id} title={t.label} description={t.disabled ? t.disabled_reason : null} disabled={t.disabled}
                          selected={choice.taskId === t.id} onSelect={() => setChoice({ ...choice, taskId: t.id, templateId: null })} />
            ))}
            {step === 2 && (fitting.length ? fitting.map((d) => (
              <ChoiceCard key={d.id} title={d.name} description={d.kind_label} note={`${d.files.toLocaleString()} files`}
                          selected={choice.datasetId === d.id} onSelect={() => setChoice({ ...choice, datasetId: d.id, templateId: null })} />
            )) : (
              <Typography variant="body2" color="text.secondary">
                No dataset of a fitting kind in this project. Upload one on the Datasets page first.
              </Typography>
            ))}
            {step === 3 && (
              <>
                <Box>
                  <Typography sx={{ fontSize: 13, fontWeight: 600 }}>Start from</Typography>
                  <Typography variant="caption">
                    {[modality?.label, task?.label, dataset?.name].filter(Boolean).join(' · ')}
                  </Typography>
                </Box>
                {!templates && <LinearProgress />}
                {(templates || []).map((t, i) => (
                  <ChoiceCard key={t.id} title={t.name} tag={t.rank_label} tagColor={i === 0 ? 'success' : 'default'}
                              description={t.description || t.task} note={estimateText(t)}
                              selected={choice.templateId === t.id} onSelect={() => setChoice({ ...choice, templateId: t.id })} />
                ))}
              </>
            )}
            {step === 4 && (
              <Stack spacing={1.5} sx={{ maxWidth: 360 }}>
                <TextField size="small" type="number" label="Output classes" value={head.numClasses}
                           helperText="Empty: taken from the dataset"
                           onChange={(e) => setHead({ ...head, numClasses: e.target.value })} slotProps={{ htmlInput: { min: 1 } }} />
                <TextField size="small" label="Graph name" value={head.name} placeholder={instance?.package?.name || ''}
                           onChange={(e) => setHead({ ...head, name: e.target.value })} />
                {!!instance?.diagnostics?.length && instance.diagnostics.map((d) => (
                  <Alert key={d.message || JSON.stringify(d)} severity={d.severity === 'error' ? 'error' : 'warning'}>{d.message}</Alert>
                ))}
              </Stack>
            )}
          </Stack>
        </Box>
        <Divider />
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2.25, py: 1.5, bgcolor: 'action.hover' }}>
          {estimate && (
            <Typography sx={{ fontSize: 12 }}>
              <Box component="span" sx={{ display: 'inline-block', width: 7, height: 7, borderRadius: '50%', bgcolor: 'primary.main', mr: 0.75 }} />
              Estimate: <b>{estimate}</b>
            </Typography>
          )}
          <Box sx={{ flexGrow: 1 }} />
          <Button variant="outlined" onClick={() => navigate(-1)}>Cancel</Button>
          <Button variant="outlined" onClick={() => { setNotice(null); setStep(step - 1); }} disabled={step === 0 || busy}>Back</Button>
          <Button variant="contained" onClick={next} disabled={!canContinue || busy}>{step === 4 ? 'Open in Model Studio' : 'Continue'}</Button>
        </Box>
      </Paper>
    </Box>
  );
}
