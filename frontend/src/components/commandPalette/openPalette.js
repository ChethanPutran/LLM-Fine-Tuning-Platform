// Opening the command palette from elsewhere in the shell (the sidebar's "Search ⌘K"): an event the palette listens to.
export const OPEN_PALETTE_EVENT = 'modelwright:command-palette';

export const openCommandPalette = () => window.dispatchEvent(new Event(OPEN_PALETTE_EVENT));
