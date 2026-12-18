// The browser URL of an API path the backend returns (e.g. a sample's content_url, '/api/v1/...'), for <img src>.
import { apiService } from '../services/api';

export const apiUrl = (path, params) => {
  const base = String(apiService.client?.defaults?.baseURL || '/api/v1');
  const url = String(path).startsWith('/api/') ? base.replace(/\/api\/v\d+\/?$/, '') + path : path;
  if (!params) return url;
  const query = new URLSearchParams(params).toString();
  return `${url}${url.includes('?') ? '&' : '?'}${query}`;
};
