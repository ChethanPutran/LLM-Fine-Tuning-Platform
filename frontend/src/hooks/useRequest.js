// Load data with an async function and keep it with its loading and error state. `loader` must be stable
// (useCallback): a new loader loads again. `reload()` refreshes without clearing what is shown. `preview` is true
// when the data is a planned endpoint's contract example (services/contractPreview.js).
import { useCallback, useEffect, useState } from 'react';
import { isPreview } from '../services/contractPreview';
import { errorText } from '../utils/plannedAction';

export function useRequest(loader) {
  const [state, setState] = useState({ loader: null, data: null, error: null });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    if (!loader) return undefined;
    let cancelled = false;
    Promise.resolve()
      .then(loader)
      .then(
        (data) => { if (!cancelled) setState({ loader, data, error: null }); },
        (err) => { if (!cancelled) setState({ loader, data: null, error: errorText(err) }); },
      );
    return () => { cancelled = true; };
  }, [loader, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  const current = Boolean(loader) && state.loader === loader;
  const data = current ? state.data : null;
  return {
    data,
    error: current ? state.error : null,
    loading: Boolean(loader) && !current,
    preview: isPreview(data),
    reload,
  };
}
