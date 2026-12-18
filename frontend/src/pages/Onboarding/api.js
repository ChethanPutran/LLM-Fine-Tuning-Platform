// Calls of the first-run page (d21 "Onboarding"; contracts in api/planned/home_build.py).
import { apiService } from '../../services/api';

export const getChecklist = () => apiService.request('/onboarding');
export const listSamples = () => apiService.request('/sample-projects');
export const instantiateSample = (id) =>
  apiService.request(`/sample-projects/${encodeURIComponent(id)}/instantiate`, { method: 'POST' });
export const getSystemMetrics = () => apiService.getSystemMetrics();
