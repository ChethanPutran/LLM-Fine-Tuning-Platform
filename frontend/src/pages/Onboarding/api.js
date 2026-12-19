// Calls of the first-run page (d21 "Onboarding"; contracts in api/schemas/workspace.py and api/schemas/sample_projects.py).
import { apiService } from '../../services/api';

export const getChecklist = () => apiService.request('/onboarding');
export const dismissOnboarding = () => apiService.request('/onboarding/dismiss', { method: 'POST' });
export const listSamples = () => apiService.request('/sample-projects');
export const instantiateSample = (id) =>
  apiService.request(`/sample-projects/${encodeURIComponent(id)}/instantiate`, { method: 'POST' });
