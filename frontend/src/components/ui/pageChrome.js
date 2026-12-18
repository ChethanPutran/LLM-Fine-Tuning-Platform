// The window chrome a page can fill in besides its toolbar actions: a heading (title and subtitle) in the toolbar, and
// a list pane between the sidebar and the content (list-and-detail screens), and a side pane on the right of the
// window (InspectorPane). Navigation provides it.
import { createContext } from 'react';

export const PageChromeContext = createContext(null);
