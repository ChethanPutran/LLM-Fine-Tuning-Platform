// API token for a backend that has API_TOKENS set (ISS-0001). Kept in this browser only.
const KEY = 'llmPlatform.auth.token';
export const AUTH_REQUIRED_EVENT = 'llm-platform:auth-required';

export const getToken = () => {
  try {
    return window.localStorage.getItem(KEY) || '';
  } catch {
    return '';
  }
};

export const setToken = (token) => {
  try {
    if (token) window.localStorage.setItem(KEY, token);
    else window.localStorage.removeItem(KEY);
  } catch {
    /* storage disabled: the token lasts until the page closes */
  }
};

export const signalAuthRequired = () => window.dispatchEvent(new Event(AUTH_REQUIRED_EVENT));
