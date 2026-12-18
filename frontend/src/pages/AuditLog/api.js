// Audit log calls (d21 "AuditLog", api/planned/admin.py). The Person filter lists users from GET /auth/users.
import { apiService } from '../../services/api';

export const loadFacets = async () => {
  const [facets, users] = await Promise.all([apiService.request('/audit/facets'), apiService.listUsers()]);
  return { facets, users };
};

export const getEvents = (params) => apiService.request('/audit/events', { params });
export const getEvent = (id) => apiService.request(`/audit/events/${encodeURIComponent(id)}`);
export const exportEvents = (params) => apiService.request('/audit/events/export', { params, responseType: 'blob' });
