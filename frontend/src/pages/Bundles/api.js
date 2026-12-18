// Bundle screen calls (d21 "Bundle", api/planned/admin.py).
import { apiService } from '../../services/api';

const id = (v) => encodeURIComponent(v);

export const getExportPreview = () => apiService.request('/bundles/export-preview');
export const startExport = (body) => apiService.request('/bundles/exports', { method: 'POST', data: body });
export const getExport = (exportId) => apiService.request(`/bundles/exports/${id(exportId)}`);
export const downloadExport = (exportId) => apiService.request(`/bundles/exports/${id(exportId)}/download`, { responseType: 'blob' });

export const uploadImport = (file) => {
  const form = new FormData();
  form.append('file', file);
  return apiService.request('/bundles/imports', { method: 'POST', data: form, headers: { 'Content-Type': 'multipart/form-data' } });
};
export const applyImport = (importId, body) => apiService.request(`/bundles/imports/${id(importId)}/apply`, { method: 'POST', data: body });
