// Calls of the Templates screen (d21 "Templates"): the pipeline template gallery.
import { apiService } from '../../services/api';

/** Templates as a list of { id, ...template }; the route answers { templates: { id: template } } today. */
export async function listTemplates() {
  const data = await apiService.request('/pipelines/templates');
  const raw = data?.templates ?? data;
  const list = Array.isArray(raw) ? raw : Object.entries(raw || {}).map(([id, t]) => ({ id, ...t }));
  return { templates: list, data };
}

export const getTemplate = (id) => apiService.request(`/pipelines/templates/${encodeURIComponent(id)}`);

export const instantiateTemplate = (id) =>
  apiService.request(`/pipelines/templates/${encodeURIComponent(id)}/instantiate`, { method: 'POST', data: {} });
