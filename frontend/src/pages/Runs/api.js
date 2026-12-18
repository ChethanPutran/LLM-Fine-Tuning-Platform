// Calls of the run screens (Logs, Checkpoints, Failed run, Lineage, Compare). Contracts: docs/design/d21 "Data and
// training"; planned endpoints answer with their contract example (isPreview).
import { apiService } from '../../services/api';

const run = (id) => `/pipelines/executions/${encodeURIComponent(id)}`;

/** Recent runs with their steps (existing endpoint). */
export const listRuns = (limit = 50) =>
  apiService.request('/pipelines/executions', { params: { limit } }).then((d) => d?.executions || []);

/** Per step: lines, warnings and errors. */
export const getLogSummary = (id) => apiService.request(`${run(id)}/log-summary`);

/** One page of structured log lines; `cursor` a<line> / b<line>, or `around` a line. */
export const getLogEntries = (id, { nodeId, levels, cursor, around, limit = 500 } = {}) =>
  apiService.request(`${run(id)}/log-entries`, {
    params: { node_id: nodeId || undefined, levels: levels || undefined, cursor, around, limit },
  });

/** Line numbers whose message contains `q`. */
export const searchLogs = (id, q, { nodeId, levels } = {}) =>
  apiService.request(`${run(id)}/log-search`, { params: { q, node_id: nodeId || undefined, levels: levels || undefined } });

/** The run's log (or one step's) as a text file, saved by the browser. */
export async function downloadLogs(id, nodeId) {
  const blob = await apiService.request(`${run(id)}/logs/download`, {
    params: { node_id: nodeId || undefined }, responseType: 'blob',
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `run-${String(id).slice(0, 8)}${nodeId ? `-${nodeId}` : ''}.log`;
  a.click();
  URL.revokeObjectURL(url);
}
