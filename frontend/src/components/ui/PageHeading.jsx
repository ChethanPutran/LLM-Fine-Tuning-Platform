// The toolbar heading of a screen: a title and a grey subtitle line (the design's 52 px pane header). Without it the
// toolbar shows the screen name from the sidebar. `children` are small controls that belong to the heading; they go
// with the toolbar actions. `beside` (optional) goes right after the title, e.g. a view switcher.
import { useContext, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { PageChromeContext } from './pageChrome';
import ToolbarActions from './ToolbarActions';

export default function PageHeading({ title, subtitle, beside = null, children }) {
  const chrome = useContext(PageChromeContext);
  const setHeading = chrome?.setHeading;
  useEffect(() => {
    if (!setHeading) return undefined;
    setHeading({ title, subtitle });
    return () => setHeading(null);
  }, [setHeading, title, subtitle]);
  return (
    <>
      {beside && chrome?.besideSlot ? createPortal(beside, chrome.besideSlot) : null}
      {children ? <ToolbarActions>{children}</ToolbarActions> : null}
    </>
  );
}
