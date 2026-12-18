// Batch inference calls (d21 "BatchInference"): the existing job endpoints plus the planned live summary and
// prediction rows (contracts in backend api/planned/ship.py).
import { apiService } from '../../services/api';

const enc = encodeURIComponent;

/** Batch inference jobs, newest first. `job_type` is the planned filter of GET /jobs; until it exists the list is filtered here. */
export const listBatchJobs = async () => {
  const data = await apiService.request('/jobs', { params: { limit: 200, job_type: 'batch_inference' } });
  return (data?.jobs || []).filter((j) => j.job_type === 'batch_inference');
};
export const getBatchSummary = (jobId) => apiService.request(`/batch-inference/jobs/${enc(jobId)}/summary`);
export const listPredictions = (jobId, params = {}) =>
  apiService.request(`/batch-inference/jobs/${enc(jobId)}/predictions`, { params: { limit: 20, ...params } });
export const createBatchJob = (config) =>
  apiService.request('/batch-inference/add', { method: 'POST', data: { config, auto_execute: true } });
export const controlJob = (jobId, action) => apiService.controlJob(jobId, action);
export const downloadArtifact = (uri) => apiService.downloadArtifact(uri);
export const getStageCatalog = () => apiService.getStageCatalog();
export const listArtifacts = () => apiService.listArtifacts(500);
