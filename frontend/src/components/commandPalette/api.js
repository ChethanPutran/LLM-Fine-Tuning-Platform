// Calls of the command palette (d21 "CommandPalette"; contracts in api/planned/home_build.py).
import { apiService } from '../../services/api';

export const search = (q, scope) => apiService.request('/search', { params: { q, scope } });
/** Run a saved pipeline (the d21 Workspace extension of POST /pipelines/execute). */
export const runPipeline = (pipelineId) =>
  apiService.request('/pipelines/execute', { method: 'POST', data: { pipeline_id: pipelineId } });
