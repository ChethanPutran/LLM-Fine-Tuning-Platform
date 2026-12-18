// The project the UI works in (ISS-0045, ISS-0057). Sent as X-Project-Id on every API call; kept in this browser.
// Everything the UI keeps in the browser (builder pipeline, saved pipelines, Model Studio draft) is kept per project.
const KEY = 'llmPlatform.project';
const CHOSEN_KEY = 'llmPlatform.projectChosen';
export const DEFAULT_PROJECT = 'default';

export const getProjectId = () => {
  try {
    return window.localStorage.getItem(KEY) || DEFAULT_PROJECT;
  } catch {
    return DEFAULT_PROJECT;
  }
};

// Whether this browser has opened a project yet: until then the app shows the projects page first.
export const isProjectChosen = () => {
  try {
    return window.localStorage.getItem(CHOSEN_KEY) === '1';
  } catch {
    return true; // storage disabled: do not trap the user on the projects page
  }
};

export const setProjectId = (projectId) => {
  try {
    if (projectId && projectId !== DEFAULT_PROJECT) window.localStorage.setItem(KEY, projectId);
    else window.localStorage.removeItem(KEY);
    window.localStorage.setItem(CHOSEN_KEY, '1');
  } catch {
    /* storage disabled: the choice lasts until the page closes */
  }
};

// Opening a project reloads the app, so every page and connection starts over in it.
export const openProject = (projectId, path = '/dashboard') => {
  setProjectId(projectId);
  window.location.assign(path);
};

// A browser-storage key within the current project. The default project keeps the unprefixed keys, so what was
// stored before projects existed stays in Default.
export const projectStorageKey = (key, projectId = getProjectId()) =>
  projectId === DEFAULT_PROJECT ? key : `p.${projectId}.${key}`;
