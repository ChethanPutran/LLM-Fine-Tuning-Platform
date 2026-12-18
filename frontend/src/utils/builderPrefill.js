// One-time hand-off from another page (e.g. Model Studio's "Train") to the
// pipeline builder: the stage to select and its starting config.
import { STORAGE_PREFIX } from '../hooks/usePersistentState';
import { projectStorageKey } from '../services/project.js';

// Per project, read when used (the project is fixed for the page's life).
const KEY = () => STORAGE_PREFIX + projectStorageKey('builder.prefill');
const DASHBOARD_TAB = () => STORAGE_PREFIX + projectStorageKey('dashboard.tab');
const BUILDER_TAB = 0;

export const setBuilderPrefill = (type, config) => {
  try {
    window.localStorage.setItem(KEY(), JSON.stringify({ type, config }));
    window.localStorage.setItem(DASHBOARD_TAB(), JSON.stringify(BUILDER_TAB));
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
