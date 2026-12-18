// Model registry calls (d21 "Models", "Export", "ModelCard"; contracts in backend api/planned/ship.py).
import { apiService } from '../../services/api';

const enc = encodeURIComponent;
const versionPath = (name, version) => `/models/${enc(name)}/versions/${enc(version)}`;

export const listModels = () => apiService.request('/models');
export const getModel = (name) => apiService.request(`/models/${enc(name)}`);
export const getModelVersion = (name, version) => apiService.request(versionPath(name, version));
export const updateModelVersion = (name, version, data) =>
  apiService.request(versionPath(name, version), { method: 'PATCH', data });

export const getExportFormats = (name, version) => apiService.request(`${versionPath(name, version)}/export-formats`);
export const startExport = (name, version, data) =>
  apiService.request(`${versionPath(name, version)}/exports`, { method: 'POST', data });

export const getModelCard = (name, version) => apiService.request(`${versionPath(name, version)}/card`);
export const saveModelCard = (name, version, data) =>
  apiService.request(`${versionPath(name, version)}/card`, { method: 'PUT', data });
export const modelCardPdf = (name, version) =>
  apiService.request(`${versionPath(name, version)}/card.pdf`, { responseType: 'blob' });

// Existing endpoints the screen uses.
export const getLineage = (uri, direction) => apiService.getLineage(uri, direction);
export const downloadArtifact = (uri) => apiService.downloadArtifact(uri);
export const deployModel = (modelPath) => apiService.createDeploymentJob({ modelPath, autoExecute: true });
