// Column view of the artifacts (d21 "Artifacts"; contracts in backend api/planned/ship.py): category counts, the
// artifacts of a category, one artifact's overview and the start of one of its files.
import { apiService } from '../../../services/api';

export const getArtifactSummary = () => apiService.request('/pipelines/artifacts/summary');
export const listArtifactEntries = (category, q) =>
  apiService.request('/pipelines/artifacts/entries', { params: { category, ...(q ? { q } : {}) } });
export const getArtifactOverview = (uri) => apiService.request('/pipelines/artifacts/overview', { params: { uri } });
export const getArtifactFilePreview = (uri, file) =>
  apiService.request('/pipelines/artifacts/preview', { params: { uri, file } });
