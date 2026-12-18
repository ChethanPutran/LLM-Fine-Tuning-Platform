// One-time hand-off from another page (e.g. Model Studio's "Train") to the
// pipeline builder: the stage to select and its starting config.
import { STORAGE_PREFIX } from '../hooks/usePersistentState';
import { projectStorageKey } from '../services/project.js';

// Per project, read when used (the project is fixed for the page's life).
const KEY = (projectId) => STORAGE_PREFIX + projectStorageKey('builder.prefill', projectId);
const DASHBOARD_TAB = (projectId) => STORAGE_PREFIX + projectStorageKey('dashboard.tab', projectId);
const BUILDER_TAB = 0;

// `projectId` defaults to the open project; a new project's template passes its own before opening it.
export const setBuilderPrefill = (type, config, projectId = undefined) => {
  try {
    window.localStorage.setItem(KEY(projectId), JSON.stringify({ type, config }));
    window.localStorage.setItem(DASHBOARD_TAB(projectId), JSON.stringify(BUILDER_TAB));
  } catch {
    /* storage full or disabled: the builder opens empty */
  }
};

/** The pending prefill, or null. Read during render; clear it after mount. */
export const peekBuilderPrefill = () => {
  try {
    const value = JSON.parse(window.localStorage.getItem(KEY()) || 'null');
    return value && typeof value.type === 'string' && typeof value.config === 'object' ? value : null;
  } catch {
    return null;
  }
};

export const clearBuilderPrefill = () => {
  try {
    window.localStorage.removeItem(KEY());
  } catch {
    /* nothing to clear */
  }
};
