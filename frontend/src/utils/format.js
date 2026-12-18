// Shared display formatting, so pages don't each carry their own copy.

/** An ISO time as local date and time; '' when missing or invalid. */
export function formatTime(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? '' : date.toLocaleString();
}

/** Steps done of total for a pipeline run, e.g. { done: 2, total: 3 }. */
export function runProgress(run) {
  const done = (run?.completed_nodes || []).length;
  const total = run?.nodes || (run?.steps || []).length;
  return { done, total };
}

/** A duration in seconds as "45s", "3m 05s" or "1h 02m"; '' when missing. */
export function formatDuration(seconds) {
  if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) return '';
  const s = Math.round(seconds);
  if (s < 60) return `${s}s`;
  const pad = (n) => String(n).padStart(2, '0');
  if (s < 3600) return `${Math.floor(s / 60)}m ${pad(s % 60)}s`;
  return `${Math.floor(s / 3600)}h ${pad(Math.floor((s % 3600) / 60))}m`;
}

/**
 * Bars for a run's step timeline: each step's offset and width as percentages of the run's span, and its duration in
 * seconds. A step still running ends at `now`; a step that has not started has no bar (left and width null).
 */
export function timelineBars(steps, now = Date.now()) {
  const ms = (iso) => {
    const t = iso ? new Date(iso).getTime() : NaN;
    return Number.isNaN(t) ? null : t;
  };
  const spans = (steps || []).map((step) => {
    const start = ms(step.started_at);
    const end = start === null ? null : (ms(step.ended_at) ?? Math.max(now, start));
    return { step, start, end };
  });
  const timed = spans.filter((s) => s.start !== null);
  if (!timed.length) return spans.map(({ step }) => ({ step, left: null, width: null, seconds: null }));
  const first = Math.min(...timed.map((s) => s.start));
  const total = Math.max(Math.max(...timed.map((s) => s.end)) - first, 1);
  return spans.map(({ step, start, end }) => (start === null
    ? { step, left: null, width: null, seconds: null }
    : {
      step,
      left: (100 * (start - first)) / total,
      width: Math.max((100 * (end - start)) / total, 0.5),
      seconds: (end - start) / 1000,
    }));
}
