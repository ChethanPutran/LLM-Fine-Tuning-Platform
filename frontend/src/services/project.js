// The project the UI works in (ISS-0045). Sent as X-Project-Id on every API call; kept in this browser.
const KEY = 'llmPlatform.project';
export const DEFAULT_PROJECT = 'default';

export const getProjectId = () => {
  try {
    return window.localStorage.getItem(KEY) || DEFAULT_PROJECT;
  } catch {
    return DEFAULT_PROJECT;
  }
};

export const setProjectId = (projectId) => {
  try {
    if (projectId && projectId !== DEFAULT_PROJECT) window.localStorage.setItem(KEY, projectId);
    else window.localStorage.removeItem(KEY);
  } catch {
    /* storage disabled: the choice lasts until the page closes */
  }
};
