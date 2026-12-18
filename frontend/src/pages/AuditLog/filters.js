// The audit log's time windows (the screen's own choices) and the query parameters of a filter state.

export const WINDOWS = [
  { id: '1', label: 'Last 24 hours', days: 1 },
  { id: '7', label: 'Last 7 days', days: 7 },
  { id: '30', label: 'Last 30 days', days: 30 },
  { id: 'all', label: 'All', days: null },
];

/** GET /audit/events (and export) parameters for the filters; empty filters are left out. */
export function queryOf(filters) {
  const days = WINDOWS.find((w) => w.id === filters.window)?.days;
  return {
    actor_id: filters.actor_id || undefined,
    action: filters.action || undefined,
    resource_type: filters.resource_type || undefined,
    since: days ? new Date(Date.now() - days * 86400000).toISOString() : undefined,
  };
}
