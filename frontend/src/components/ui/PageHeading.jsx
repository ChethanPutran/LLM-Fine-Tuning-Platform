// The toolbar heading of a screen: a title and a grey subtitle line (the design's 52 px pane header). Without it the
// toolbar shows the screen name from the sidebar. `children` are small controls that belong to the heading; they go
// with the toolbar actions.
import { useContext, useEffect } from 'react';
import { PageChromeContext } from './pageChrome';
import ToolbarActions from './ToolbarActions';

export default function PageHeading({ title, subtitle, children }) {
  const chrome = useContext(PageChromeContext);
  const setHeading = chrome?.setHeading;
  useEffect(() => {
    if (!setHeading) return undefined;
    setHeading({ title, subtitle });
    return () => setHeading(null);
  }, [setHeading, title, subtitle]);
  return children ? <ToolbarActions>{children}</ToolbarActions> : null;
}
