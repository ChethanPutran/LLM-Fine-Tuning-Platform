// Bundle screen calls (d21 "Bundle", api/planned/admin.py).
import { apiService } from '../../services/api';
import { getProjectId } from '../../services/project.js';

const id = (v) => encodeURIComponent(v);

export const getExportPreview = () => apiService.request('/bundles/export-preview');
/** The export preview and the current project's name (for the dialog's subtitle). */
export const loadExport = async () => {
  const [preview, projects] = await Promise.all([getExportPreview(), apiService.listProjects()]);
  const project = (projects || []).find((p) => p.id === getProjectId());
  return { preview, projectName: project?.name || getProjectId() };
};
export const startExport = (body) => apiService.request('/bundles/exports', { method: 'POST', data: body });
export const getExport = (exportId) => apiService.request(`/bundles/exports/${id(exportId)}`);
export const downloadExport = (exportId) => apiService.request(`/bundles/exports/${id(exportId)}/download`, { responseType: 'blob' });

export const uploadImport = (file) => {
  const form = new FormData();
  form.append('file', file);
  return apiService.request('/bundles/imports', { method: 'POST', data: form, headers: { 'Content-Type': 'multipart/form-data' } });
};
export const applyImport = (importId, body) => apiService.request(`/bundles/imports/${id(importId)}/apply`, { method: 'POST', data: body });
