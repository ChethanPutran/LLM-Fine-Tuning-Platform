// The websocket context object and its hook (kept out of WebSocketContext.jsx, which exports only the provider).
import { createContext, useContext } from 'react';

export const WebSocketContext = createContext(null);

export const useWebSocketContext = () => {
  const context = useContext(WebSocketContext);
  if (!context) {
    throw new Error('useWebSocketContext must be used within WebSocketProvider');
  }
  return context;
};
