// Calls of the new-model wizard (d21 "TaskWizard"; contracts in api/schemas/model_studio.py).
import { apiService } from '../../services/api';

export const listTasks = () => apiService.request('/model-studio/tasks');
export const listDatasets = () => apiService.listDatasets();
export const getDatasetDetails = (id) => apiService.getDatasetDetails(id);
/** Templates ranked for a modality, task and dataset (the filters are the d21 extension of this route). */
export const listTemplates = (modality, taskId, datasetId) =>
  apiService.request('/model-studio/templates', { params: { modality, task_id: taskId, dataset_id: datasetId } });
export const instantiate = (templateId, body) =>
  apiService.request(`/model-studio/templates/${encodeURIComponent(templateId)}/instantiate`, { method: 'POST', data: body });
export const saveGraph = (pkg) => apiService.createModelGraph(pkg);
