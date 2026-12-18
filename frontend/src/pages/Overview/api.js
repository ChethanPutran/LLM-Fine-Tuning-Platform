// Calls of the project overview (d21 "Overview"; contracts in api/planned/home_build.py).
import { apiService } from '../../services/api';

export const getProject = (id) => apiService.request(`/projects/${encodeURIComponent(id)}`);
export const getOverview = (id) => apiService.request(`/projects/${encodeURIComponent(id)}/overview`);
export const listActivity = () => apiService.request('/activity', { params: { limit: 5 } });
