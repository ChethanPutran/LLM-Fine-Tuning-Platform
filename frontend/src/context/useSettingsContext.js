// The settings context object and its hook (kept out of SettingsContext.jsx, which exports only the provider).
import { createContext, useContext } from 'react';

export const SettingsContext = createContext(null);

export const useSettingsContext = () => {
  const context = useContext(SettingsContext);
  if (!context) {
    throw new Error('useSettingsContext must be used within SettingsProvider');
  }
  return context;
};
