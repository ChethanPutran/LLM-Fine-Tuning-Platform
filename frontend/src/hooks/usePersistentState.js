// useState that survives a page refresh (localStorage). A corrupt or
// unexpected stored value falls back to `initial` instead of crashing.

import { useEffect, useState } from 'react';

export const STORAGE_PREFIX = 'llmPlatform.';

const read = (key, initial, validate) => {
  try {
    const raw = window.localStorage.getItem(STORAGE_PREFIX + key);
    if (raw == null) return initial;
    const value = JSON.parse(raw);
    return !validate || validate(value) ? value : initial;
  } catch {
    return initial;
  }
};

export const usePersistentState = (key, initial, validate) => {
  const [value, setValue] = useState(() => read(key, initial, validate));
  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_PREFIX + key, JSON.stringify(value));
    } catch {
      // storage full or disabled: keep working in memory
    }
  }, [key, value]);
  return [value, setValue];
};

export const clearPersistentState = () => {
  try {
    Object.keys(window.localStorage)
      .filter((k) => k.startsWith(STORAGE_PREFIX))
      .forEach((k) => window.localStorage.removeItem(k));
  } catch {
    // ignore
  }
};
