// Calls of the Federated screen (d21 "Federated", a preview: the whole backend is planned).
import { apiService } from '../../services/api';

const job = (id) => `/federated-jobs/${encodeURIComponent(id)}`;

export const getOptions = () => apiService.request('/federated/options');
export const listJobs = () => apiService.request('/federated-jobs');
export const getJob = (id) => apiService.request(job(id));
export const getRounds = (id) => apiService.request(`${job(id)}/rounds`);
export const getContributions = (id, round) => apiService.request(`${job(id)}/rounds/${round}/contributions`);
export const saveSettings = (id, settings) => apiService.request(`${job(id)}/settings`, { method: 'PATCH', data: settings });
export const controlJob = (id, action) => apiService.request(`${job(id)}/${action}`, { method: 'POST' });
