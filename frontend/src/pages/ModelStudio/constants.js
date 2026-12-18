// Shared constants for Model Studio (kept out of component files for fast refresh).
export const DRAG_TYPE = 'application/x-mgir-component';
export const VALIDATE_DEBOUNCE_MS = 350;
// A card node's handles (d09 §5.1 layout.$view): the side ones for edges along a row, `<port>:top` / `<port>:bottom`
// for edges between rows. connectionPort() maps either back to the port.
export const CARD_TOP = ':top';
export const CARD_BOTTOM = ':bottom';
export const connectionPort = (handle) => String(handle || '').replace(/:(top|bottom)$/, '');
