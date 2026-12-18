// Running and recent pipeline runs: per-step status, pause/resume/stop for
// the run and each step, and step settings (editable until the step starts).

import React, { useMemo, useState } from 'react';
import {
  Alert, Box, Button, Card, CardActionArea, CardContent, Chip, Dialog, DialogActions,
  DialogContent, DialogTitle, FormControl, FormControlLabel, Grid, IconButton, InputLabel,
  LinearProgress, MenuItem, Select, Stack, Switch, TextField, Tooltip, Typography,
} from '@mui/material';
import {
  Pause, PlayArrow, Stop, Settings as SettingsIcon, OpenInNew, Refresh, AccountTree, Bookmarks,
} from '@mui/icons-material';
import { Link as RouterLink } from 'react-router-dom';
import { apiService } from '../../../services/api';
import { STAGE_DEFINITIONS } from '../../../constants/pipelineStages';
import { LIVE_RUN_STATES } from '../../../hooks/usePipelineRuns';
import { NODE_TO_STAGE } from '../../../constants/nodeTypes';
import { DataCollectionMonitor } from './DataCollectionMonitor';
import { TrainingCharts } from './TrainingCharts';
import { StepStats } from './StepStats';
import { LineageDialog } from './LineageDialog';
import StepTimeline from './StepTimeline';
import { StatusDot } from '../../../components/ui';
import { formatTime, runProgress } from '../../../utils/format';


const FINISHED = new Set(['completed', 'failed', 'cancelled', 'skipped']);
// Step types (JobType values) that train a model and keep checkpoints.
const TRAINING_TYPES = new Set(['model_training', 'model_finetuning']);


const errText = (err) =>
  (typeof err?.detail === 'string' && err.detail) || err?.message || 'Request failed';

/* ------------------------------------------------------------------ */
/* Settings dialog                                                     */
/* ------------------------------------------------------------------ */

const FieldInput = ({ field, value, onChange, disabled }) => {
  if (field.type === 'boolean') {
    return (
      <FormControlLabel
        control={<Switch checked={!!value} onChange={(e) => onChange(e.target.checked)} disabled={disabled} />}
        label={field.label}
      />
    );
  }
  if (field.type === 'select' && Array.isArray(field.options)) {
    const options = field.options.map((o) => (typeof o === 'object' ? o : { value: o, label: String(o) }));
    return (
      <FormControl size="small" fullWidth disabled={disabled}>
        <InputLabel>{field.label}</InputLabel>
        <Select
          label={field.label}
          value={value ?? ''}
          onChange={(e) => onChange(e.target.value)}
        >
          {/* keep the current value selectable even if it isn't a preset */}
          {value != null && !options.some((o) => String(o.value) === String(value)) && (
            <MenuItem value={value}>{String(value)}</MenuItem>
          )}
          {options.map((o) => (
            <MenuItem key={o.value} value={typeof value === 'number' ? Number(o.value) : o.value}>
              {o.label}
            </MenuItem>
          ))}
        </Select>
      </FormControl>
    );
  }
  if (field.type === 'multiselect' && Array.isArray(field.options)) {
    const selected = Array.isArray(value) ? value : [];
    return (
      <Box>
        <Typography variant="caption" color="text.secondary">{field.label}</Typography>
        <Stack direction="row" flexWrap="wrap" gap={0.75} sx={{ mt: 0.5 }}>
          {field.options.map((o) => {
            const on = selected.includes(o.value);
            return (
              <Chip
                key={o.value}
                label={o.label}
                color={on ? 'primary' : 'default'}
                variant={on ? 'filled' : 'outlined'}
                disabled={disabled}
                onClick={() => onChange(on ? selected.filter((v) => v !== o.value) : [...selected, o.value])}
              />
            );
          })}
        </Stack>
      </Box>
    );
  }
  const numeric = field.type === 'number' || field.type === 'slider' || typeof value === 'number';
  return (
    <TextField
      size="small"
      fullWidth
      label={field.label}
      type={numeric ? 'number' : 'text'}
      value={value ?? ''}
      disabled={disabled}
      inputProps={{ min: field.min, max: field.max, step: field.step || 'any' }}
      onChange={(e) => onChange(numeric && e.target.value !== '' ? Number(e.target.value) : e.target.value)}
    />
  );
};

const StepSettingsDialog = ({ open, onClose, run, step, notify }) => {
  const stageType = NODE_TO_STAGE[step?.type] || step?.type;
  const def = STAGE_DEFINITIONS.find((d) => d.id === stageType);
  const settings = useMemo(() => step?.settings || {}, [step]);
  const known = useMemo(
    () => [...(def?.fields || []), ...(def?.advancedFields || [])].filter((f) => f.key in settings),
    [def, settings]
  );
  const [draft, setDraft] = useState(settings);
  const [json, setJson] = useState(() => JSON.stringify(settings, null, 2));
  const [mode, setMode] = useState('form');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  if (!step) return null;
  const editable = step.editable;

  const save = async () => {
    let next = draft;
    if (mode === 'json') {
      try {
        next = JSON.parse(json);
      } catch {
        setError('Settings JSON is not valid');
        return;
      }
    }
    const changes = Object.fromEntries(
      Object.entries(next).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(settings[k]))
    );
    if (!Object.keys(changes).length) {
      onClose();
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await apiService.updateExecutionStepSettings(run.execution_id, step.node_id, changes);
      notify?.(`${step.name}: settings saved`, 'success');
      onClose(true);
    } catch (err) {
      setError(errText(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onClose={() => onClose()} maxWidth="sm" fullWidth>
      <DialogTitle>
        {step.name} settings
        <StatusDot status={step.status} sx={{ ml: 1.5 }} />
      </DialogTitle>
      <DialogContent dividers>
        {!editable && (
          <Alert severity="info" sx={{ mb: 2 }}>
            This step has already {step.status === 'running' ? 'started' : 'finished'}, so its settings can't
            change in this run. Use “Open in builder” to edit them and run the pipeline again.
          </Alert>
        )}
        <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
          <Chip label="Form" color={mode === 'form' ? 'primary' : 'default'} onClick={() => setMode('form')} />
          <Chip
            label="All settings (JSON)"
            color={mode === 'json' ? 'primary' : 'default'}
            onClick={() => {
              setJson(JSON.stringify(draft, null, 2));
              setMode('json');
            }}
          />
        </Stack>
        {mode === 'form' ? (
          <Stack spacing={2}>
            {known.length === 0 && (
              <Typography variant="body2" color="text.secondary">
                No form fields for this step type; use the JSON view.
              </Typography>
            )}
            {known.map((f) => (
              <FieldInput
                key={f.key}
                field={f}
                value={draft[f.key]}
                disabled={!editable}
                onChange={(v) => setDraft((d) => ({ ...d, [f.key]: v }))}
              />
            ))}
          </Stack>
        ) : (
          <TextField
            multiline
            fullWidth
            minRows={10}
            value={json}
            disabled={!editable}
            onChange={(e) => setJson(e.target.value)}
            sx={{ '& textarea': { fontFamily: 'monospace', fontSize: 12 } }}
          />
        )}
        {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}
      </DialogContent>
      <DialogActions>
        <Button onClick={() => onClose()}>Close</Button>
        {editable && (
          <Button variant="contained" onClick={save} disabled={saving}>
            Save
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
};

/* ------------------------------------------------------------------ */
/* Run + step rows                                                     */
/* ------------------------------------------------------------------ */

const Controls = ({ paused, onAction, what, disabledStop }) => {
  const [busy, setBusy] = useState(false);
  const act = async (action, e) => {
    e?.stopPropagation();
    setBusy(true);
    try {
      await onAction(action);
    } finally {
      setBusy(false);
    }
  };
  return (
    <Stack direction="row" onClick={(e) => e.stopPropagation()}>
      <Tooltip title={paused ? `Resume ${what}` : `Pause ${what}`}>
        <span>
          <IconButton size="small" disabled={busy} onClick={(e) => act(paused ? 'resume' : 'pause', e)}>
            {paused ? <PlayArrow fontSize="small" /> : <Pause fontSize="small" />}
          </IconButton>
        </span>
      </Tooltip>
      <Tooltip title={`Stop ${what}`}>
        <span>
          <IconButton size="small" color="error" disabled={busy || disabledStop} onClick={(e) => act('stop', e)}>
            <Stop fontSize="small" />
          </IconButton>
        </span>
      </Tooltip>
    </Stack>
  );
};

const StepRow = ({ run, step, live, onAction, onSettings, collection, onScraperControl, onResume }) => {
  const [lineageOf, setLineageOf] = useState(null);
  const paused = step.control === 'paused';
  const output = step.outputs?.endpoint || step.outputs?.model_path || step.outputs?.output_path
    || step.outputs?.report_path || step.outputs?.model_graph;
  const status = step.status === 'running' && paused ? 'paused' : step.status;
  return (
    <Box sx={{ p: 1.25, border: 1, borderColor: 'divider', borderRadius: 1.5 }}>
      <Stack direction="row" alignItems="center" spacing={1}>
        <Box sx={{ flexGrow: 1, minWidth: 0 }}>
          <Typography variant="subtitle2" noWrap>{step.name}</Typography>
          <Typography variant="caption" color="text.secondary">
            {NODE_TO_STAGE[step.type] || step.type}
            {step.depends_on?.length ? ` · after ${step.depends_on.join(', ')}` : ''}
          </Typography>
        </Box>
        <StatusDot status={status} />
        {step.control === 'stopped' && !FINISHED.has(step.status) && (
          <Chip size="small" label="stopping" color="warning" variant="outlined" />
        )}
        <Tooltip title={step.editable ? 'Edit settings' : 'View settings'}>
          <IconButton size="small" onClick={() => onSettings(step)}>
            <SettingsIcon fontSize="small" />
          </IconButton>
        </Tooltip>
        {live && !FINISHED.has(step.status) && (
          <Controls
            what={step.name}
            paused={paused}
            onAction={(action) => onAction(run, step, action)}
          />
        )}
      </Stack>
      {step.status === 'running' && step.message && (
        <Typography variant="caption" color="text.secondary" display="block" noWrap sx={{ mt: 0.5 }}>
          {step.message}
        </Typography>
      )}
      {step.summary && (
        <Typography variant="body2" sx={{ mt: 0.5 }}>{step.summary}</Typography>
      )}
      <StepStats stats={step.stats} />
      <TrainingCharts series={step.metric_series} />
      {step.outputs?.endpoint && (
        <Typography variant="caption" display="block">
          Endpoint: <a href={`${step.outputs.endpoint}/docs`} target="_blank" rel="noreferrer">{step.outputs.endpoint}</a>
          {step.outputs.routes && ` (${step.outputs.routes})`}
        </Typography>
      )}
      {(step.outputs?.model_path || step.outputs?.output_path) && !step.outputs?.endpoint && (
        <Typography variant="caption" color="text.secondary" display="block" noWrap
                    title={step.outputs.model_path || step.outputs.output_path}>
          Output: {step.outputs.model_path || step.outputs.output_path}
        </Typography>
      )}
      {output && step.status === 'completed' && (
        <Button size="small" startIcon={<AccountTree />} sx={{ mt: 0.5, mr: 1 }} onClick={() => setLineageOf(output)}>
          Lineage
        </Button>
      )}
      <LineageDialog uri={lineageOf} onClose={() => setLineageOf(null)} onNavigate={setLineageOf} />
      {step.outputs?.checkpoint && onResume && (
        <Button size="small" startIcon={<PlayArrow />} sx={{ mt: 0.5 }} onClick={() => onResume(step)}>
          Resume training from its checkpoint
        </Button>
      )}
      {step.status === 'running' && (
        <LinearProgress
          variant={step.progress ? 'determinate' : 'indeterminate'}
          value={step.progress || 0}
          sx={{ mt: 1, height: 5, borderRadius: 3 }}
        />
      )}
      {step.error && (
        <Typography variant="caption" color={step.status === 'cancelled' ? 'warning.main' : 'error'} display="block" sx={{ mt: 0.5 }}>
          {step.error}
        </Typography>
      )}
      {step.status === 'failed' && (
        <Button size="small" sx={{ mt: 0.5 }} component={RouterLink}
                to={`/runs/${encodeURIComponent(run.execution_id)}/failure?step=${encodeURIComponent(step.node_id)}`}>
          Why it failed
        </Button>
      )}
      {collection && (
        <Box sx={{ mt: 1 }}>
          <DataCollectionMonitor
            snapshot={collection.snapshot}
            onControl={(scraperId, action) => onScraperControl(step.job_id, scraperId, action)}
          />
        </Box>
      )}
    </Box>
  );
};

export const PipelineRunsTab = ({
  runs, error, refresh, onOpenInBuilder, notify, collectionByJob = {}, onScraperControl, onResumeStep,
}) => {
  const [selectedId, setSelectedId] = useState(null);
  const [settingsStep, setSettingsStep] = useState(null);

  const selected = runs.find((r) => r.execution_id === selectedId) || runs[0] || null;

  const runAction = async (run, action) => {
    try {
      await apiService.controlExecution(run.execution_id, action);
      notify?.(`Pipeline ${action} requested`, action === 'resume' ? 'success' : 'warning');
    } catch (err) {
      notify?.(errText(err), 'error');
    }
    refresh();
  };

  const stepAction = async (run, step, action) => {
    try {
      const res = await apiService.controlExecutionStep(run.execution_id, step.node_id, action);
      notify?.(`${step.name}: ${res?.note || action}`, action === 'resume' ? 'success' : 'warning');
    } catch (err) {
      notify?.(errText(err), 'error');
    }
    refresh();
  };

  return (
    <Grid container spacing={3}>
      <Grid item xs={12} md={4}>
        <Card>
          <CardContent>
            <Stack direction="row" alignItems="center" sx={{ mb: 1 }}>
              <Typography variant="h6" sx={{ flexGrow: 1 }}>Pipeline runs</Typography>
              <IconButton size="small" onClick={refresh}><Refresh fontSize="small" /></IconButton>
            </Stack>
            {error && <Alert severity="warning" sx={{ mb: 1 }}>{error}</Alert>}
            {runs.length === 0 && (
              <Typography color="text.disabled" textAlign="center" py={4}>
                No pipeline runs yet. Build a pipeline and press Run.
              </Typography>
            )}
            <Stack spacing={1} sx={{ maxHeight: 620, overflowY: 'auto' }}>
              {runs.map((r) => {
                const { done, total } = runProgress(r);
                const live = LIVE_RUN_STATES.has(r.status);
                const isSel = selected?.execution_id === r.execution_id;
                return (
                  <Card key={r.execution_id} variant="outlined"
                        sx={{ borderColor: isSel ? 'primary.main' : 'divider', borderWidth: isSel ? 2 : 1 }}>
                    <CardActionArea onClick={() => setSelectedId(r.execution_id)} sx={{ p: 1.25 }}>
                      <Stack direction="row" alignItems="center" spacing={1}>
                        <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                          <Typography variant="subtitle2" noWrap>{r.pipeline_name || 'Pipeline'}</Typography>
                          <Typography variant="caption" color="text.secondary" display="block">
                            {formatTime(r.started_at)} · {done}/{total} steps done
                          </Typography>
                        </Box>
                        <StatusDot status={r.status} />
                      </Stack>
                      {live && (
                        <LinearProgress
                          variant="determinate"
                          value={total ? (100 * done) / total : 0}
                          sx={{ mt: 1, height: 4, borderRadius: 2 }}
                        />
                      )}
                    </CardActionArea>
                  </Card>
                );
              })}
            </Stack>
          </CardContent>
        </Card>
      </Grid>

      <Grid item xs={12} md={8}>
        {selected ? (
          <Card>
            <CardContent>
              <Stack direction="row" alignItems="center" spacing={1} sx={{ mb: 1 }}>
                <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                  <Typography variant="h6" noWrap>{selected.pipeline_name || 'Pipeline'}</Typography>
                  <Typography variant="caption" color="text.secondary">
                    Run {selected.execution_id} · started {formatTime(selected.started_at)}
                    {selected.ended_at ? ` · ended ${formatTime(selected.ended_at)}` : ''}
                  </Typography>
                </Box>
                <StatusDot status={selected.status} />
                {LIVE_RUN_STATES.has(selected.status) && (
                  <Controls
                    what="pipeline"
                    paused={selected.status === 'paused' || selected.control === 'paused'}
                    onAction={(action) => runAction(selected, action)}
                  />
                )}
                {(selected.steps || []).some((st) => TRAINING_TYPES.has(st.type)) && (
                  <Button size="small" startIcon={<Bookmarks />} component={RouterLink}
                          to={`/runs/${encodeURIComponent(selected.execution_id)}/checkpoints`}>
                    Checkpoints
                  </Button>
                )}
                <Button
                  size="small"
                  startIcon={<OpenInNew />}
                  onClick={() => onOpenInBuilder(selected)}
                >
                  Open in builder
                </Button>
              </Stack>
              {selected.control === 'paused' && selected.status !== 'paused' && (
                <Alert severity="warning" sx={{ mb: 1 }}>
                  Pause requested: data collection pauses right away; other running steps finish
                  first, and no new step starts until you resume.
                </Alert>
              )}
              {selected.error && <Alert severity="error" sx={{ mb: 1 }}>{selected.error}</Alert>}
              <StepTimeline steps={selected.steps} />
              <Stack spacing={1}>
                {(selected.steps || []).map((step) => (
                  <StepRow
                    key={step.node_id}
                    run={selected}
                    step={step}
                    live={LIVE_RUN_STATES.has(selected.status)}
                    onAction={stepAction}
                    onSettings={setSettingsStep}
                    collection={step.job_id ? collectionByJob[step.job_id] : null}
                    onScraperControl={onScraperControl}
                    onResume={onResumeStep}
                  />
                ))}
              </Stack>
            </CardContent>
          </Card>
        ) : (
          <Card>
            <CardContent>
              <Typography color="text.disabled" textAlign="center" py={6}>
                Select a run to see its steps.
              </Typography>
            </CardContent>
          </Card>
        )}
      </Grid>

      {settingsStep && selected && (
        <StepSettingsDialog
          key={`${selected.execution_id}:${settingsStep.node_id}`}
          open
          run={selected}
          step={(selected.steps || []).find((s) => s.node_id === settingsStep.node_id) || settingsStep}
          notify={notify}
          onClose={(saved) => {
            setSettingsStep(null);
            if (saved) refresh();
          }}
        />
      )}
    </Grid>
  );
};
