// Calls of the dataset screens (d21 "Datasets" and "DatasetExplorer"). Planned endpoints answer with their contract
// example (isPreview).
import { apiService } from '../../services/api';

const ds = (id) => `/datasets/${encodeURIComponent(id)}`;

/** Uploaded datasets (existing endpoint). */
export const listDatasets = () => apiService.request('/datasets');
/** One dataset with its version and counts. */
export const getDataset = (id) => apiService.request(ds(id));
/** Class balance, splits, image sizes and histograms of a version. */
export const getStatistics = (id, version) => apiService.request(`${ds(id)}/statistics`, { params: { version } });
/** Quality checks of a version. */
export const getQuality = (id, version) => apiService.request(`${ds(id)}/quality`, { params: { version } });
/** The samples behind one quality check. */
export const getQualityItems = (id, checkId, version, cursor) =>
  apiService.request(`${ds(id)}/quality/${encodeURIComponent(checkId)}/items`, { params: { version, cursor, limit: 50 } });
/** Versions, newest first. */
export const getVersions = (id) => apiService.request(`${ds(id)}/versions`);
/** Rows added and removed and schema changes of a version against another (default its parent). */
export const getVersionDiff = (id, version, against) =>
  apiService.request(`${ds(id)}/versions/${encodeURIComponent(version)}/diff`, { params: { against } });
/** A page of samples, optionally of one label. */
export const getSamples = (id, { version, label, cursor } = {}) =>
  apiService.request(`${ds(id)}/samples`, { params: { version, label: label || undefined, cursor, limit: 60 } });
/** Files and first records (existing endpoint). */
export const getDetails = (id) => apiService.request(`${ds(id)}/details`);

/** The browser URL of an API path such as a sample's content_url ('/api/v1/...'). */
export const apiUrl = (path) => {
  const base = String(apiService.client?.defaults?.baseURL || '/api/v1');
  return path.startsWith('/api/') ? base.replace(/\/api\/v\d+\/?$/, '') + path : path;
};
