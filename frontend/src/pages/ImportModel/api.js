// Calls of the Import model screen (d21 "ImportModel"; contracts in api/schemas/model_import.py).
import { apiService } from '../../services/api';

export const listSources = () => apiService.request('/model-studio/import-sources');
export const analyse = (body) => apiService.request('/model-studio/imports/analyses', { method: 'POST', data: body });
export const startImport = (body) => apiService.request('/model-studio/imports', { method: 'POST', data: body });
export const getGraph = (id) => apiService.getModelGraph(id);
