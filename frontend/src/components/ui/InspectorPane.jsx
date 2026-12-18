// The inspector pane of a screen: a full-height column on the right of the window with its own 52 px header (a title,
// or any `header` node; `actions` go on the right of a title) and a scrolling body. Navigation places it and narrows the toolbar and content to fit.
import { useContext, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { Box, Typography } from '@mui/material';
import { PageChromeContext } from './pageChrome';

export const INSPECTOR_WIDTH = 300;

// `headerSx` restyles the header (e.g. its side padding); `actions` go after the title.
export default function InspectorPane({ title, header, actions = null, width = INSPECTOR_WIDTH, bodySx, headerSx, children }) {
  const chrome = useContext(PageChromeContext);
  const setInspectorWidth = chrome?.setInspectorWidth;
  useEffect(() => {
    if (!setInspectorWidth) return undefined;
    setInspectorWidth(width);
    return () => setInspectorWidth(0);
  }, [setInspectorWidth, width]);
  if (!chrome?.inspectorSlot) return null;
  return createPortal(
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', minHeight: 0 }}>
      <Box sx={{ height: 52, flexShrink: 0, display: 'flex', alignItems: 'center', gap: 1, px: 2, borderBottom: 1, borderColor: 'divider', boxSizing: 'border-box', ...headerSx }}>
        {header || <Typography component="h2" sx={{ fontSize: 13, fontWeight: 600, lineHeight: 'normal', flexGrow: 1 }} noWrap>{title}</Typography>}
        {!header && actions}
      </Box>
      <Box sx={{ flexGrow: 1, overflowY: 'auto', p: '14px 16px', ...bodySx }}>{children}</Box>
    </Box>,
    chrome.inspectorSlot,
  );
}
