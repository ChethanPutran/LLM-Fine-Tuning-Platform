// Words and figures of the Runs screen, from a run of GET /pipelines/executions (run_number, headline_metric, steps).
import { utcDate } from '../time';

const STATUS = {
  running: ['Running', 'info.main'],
  paused: ['Paused', 'warning.main'],
  pending: ['Queued', 'text.secondary'],
  completed: ['Completed', 'success.main'],
  cancelled: ['Stopped', 'warning.main'],
  interrupted: ['Interrupted', 'warning.main'],
  failed: ['Failed', 'error.main'],
};

/** Seconds a step has run (to `now` while it runs); null before it starts. */
export function stepSeconds(step, now = Date.now()) {
  if (!step?.started_at) return null;
  const end = step.ended_at ? utcDate(step.ended_at).getTime() : now;
  return Math.max(0, (end - utcDate(step.started_at).getTime()) / 1000);
}

/** The run's step time: every step's run time added up (queueing and pauses left out); null when no step kept times. */
export function runSeconds(run, now = Date.now()) {
  const times = (run?.steps || []).map((s) => stepSeconds(s, now)).filter((t) => t !== null);
  return times.length ? times.reduce((a, b) => a + b, 0) : null;
}

/** "9:40" (a finished time) or, with `clock`, "06:12" (a running timer). */
export function minutesSeconds(seconds, { clock = false } = {}) {
  if (seconds === null || seconds === undefined) return '';
  const s = Math.round(seconds);
  const m = Math.floor(s / 60);
  return `${clock ? String(m).padStart(2, '0') : m}:${String(s % 60).padStart(2, '0')}`;
}

/** The status line of a run in the list: its state, then what matters for it. */
export function runLine(run, now = Date.now()) {
  const [word, color] = STATUS[run.status] || [run.status, 'text.secondary'];
  const steps = run.steps || [];
  const parts = [word];
  if (run.status === 'running' || run.status === 'paused') {
    const step = steps.find((s) => s.status === 'running' || s.status === 'paused');
    if (step) parts.push(`${step.name}${typeof step.progress === 'number' ? ` ${Math.round(step.progress)}%` : ''}`);
    const t = runSeconds(run, now);
    if (t !== null) parts.push(minutesSeconds(t, { clock: true }));
  } else if (run.status === 'failed') {
    const step = steps.find((s) => s.status === 'failed');
    if (step) parts.push(step.name);
  } else if (run.status === 'cancelled') {
    if (steps.some((s) => s.outputs?.checkpoint)) parts.push('checkpoint kept');
  } else {
    const m = run.headline_metric;
    if (m) parts.push(`${m.label} ${m.value.toFixed(3)}`);
    const t = runSeconds(run, now);
    if (t !== null && run.status === 'completed') parts.push(minutesSeconds(t));
  }
  return { text: `● ${parts.join(' · ')}`, color };
}

/** The training step of a run (the one that charts metrics), else its running step. */
export const trainingStep = (steps) =>
  (steps || []).find((s) => s.type === 'model_training' || s.type === 'model_finetuning' || s.type === 'training')
  || (steps || []).find((s) => s.status === 'running');
