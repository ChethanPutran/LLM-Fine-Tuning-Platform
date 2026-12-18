// Calls of the Templates screen (d21 "Templates"): the pipeline template gallery.
import { apiService } from '../../services/api';

/** { templates: [...], modalities: [{ id, label }] } */
export const listTemplates = () => apiService.request('/pipelines/templates');

export const getTemplate = (id) => apiService.request(`/pipelines/templates/${encodeURIComponent(id)}`);

/** { template_id, stages: [{ id, type, name, config }] }: stages for the pipeline canvas. */
export const instantiateTemplate = (id) =>
  apiService.request(`/pipelines/templates/${encodeURIComponent(id)}/instantiate`, { method: 'POST' });
