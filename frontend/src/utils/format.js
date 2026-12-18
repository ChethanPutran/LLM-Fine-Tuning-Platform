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
