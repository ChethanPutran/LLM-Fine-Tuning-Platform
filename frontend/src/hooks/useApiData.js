// Load data for a screen: `load` is a memoised function (useCallback) that returns a promise, or null to load nothing.
// The data is kept per `load`, so changing its dependencies reloads; `reload()` fetches again with the same function.
// Errors become readable text. A planned endpoint's contract example arrives like any other response and is marked
// (services/contractPreview.js: isPreview).
import { useCallback, useEffect, useState } from 'react';
import { errorText } from '../utils/plannedAction';

export { errorText };

export function useApiData(load) {
  const [tick, setTick] = useState(0);
  const [state, setState] = useState({ load: null, tick: -1, data: null, error: null });

  useEffect(() => {
    if (!load) return undefined;
    let cancelled = false;
    Promise.resolve()
      .then(load)
      .then((data) => { if (!cancelled) setState({ load, tick, data, error: null }); })
      .catch((err) => { if (!cancelled) setState({ load, tick, data: null, error: errorText(err) }); });
    return () => { cancelled = true; };
  }, [load, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  const current = state.load === load;
  return {
    // Keep showing the previous data while a reload of the same request is on its way.
    data: current ? state.data : null,
    error: current ? state.error : null,
    loading: Boolean(load) && (!current || state.tick !== tick),
    reload,
  };
}

export default useApiData;
