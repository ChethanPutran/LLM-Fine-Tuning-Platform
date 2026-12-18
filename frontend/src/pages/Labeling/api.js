// Calls of the Labeling screen (d21 "Labeling"). Planned endpoints answer with their contract example.
import { apiService } from '../../services/api';
import { isPreview } from '../../services/contractPreview';

const task = (id) => `/labeling-tasks/${encodeURIComponent(id)}`;

export const listTasks = () => apiService.request('/labeling-tasks');
export const getTask = (id) => apiService.request(task(id));
export const getQueue = (id) => apiService.request(`${task(id)}/queue`, { params: { limit: 10 } });
export const getItem = (id, itemId) => apiService.request(`${task(id)}/items/${encodeURIComponent(itemId)}`);
export const submitAnnotation = (id, itemId, body) =>
  apiService.request(`${task(id)}/items/${encodeURIComponent(itemId)}/annotations`, { method: 'POST', data: body });
export const deleteAnnotation = (id, annotationId) =>
  apiService.request(`${task(id)}/annotations/${encodeURIComponent(annotationId)}`, { method: 'DELETE' });
export const skipItem = (id, itemId) => apiService.request(`${task(id)}/items/${encodeURIComponent(itemId)}/skip`, { method: 'POST' });
export const getDisagreements = (id) => apiService.request(`${task(id)}/disagreements`, { params: { limit: 50 } });
export const saveVersion = (id, body) => apiService.request(`${task(id)}/dataset-versions`, { method: 'POST', data: body });

/** Download the annotations in one of the task's export formats. */
export async function exportAnnotations(id, format) {
  const blob = await apiService.request(`${task(id)}/export`, { params: { format }, responseType: 'blob' });
  if (isPreview(blob)) return blob;
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `labels-${id}-${format}`;
  a.click();
  URL.revokeObjectURL(url);
  return blob;
}
