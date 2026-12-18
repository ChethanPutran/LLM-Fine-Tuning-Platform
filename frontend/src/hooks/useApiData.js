// Loads data for a screen with an async loader (a useCallback of the caller), and reloads it on demand. Errors become
// readable text. Planned endpoints answer with contract example data (services/contractPreview.js), marked isPreview.
import { useCallback, useEffect, useState } from 'react';
import { errorText } from '../utils/plannedAction';

export function useApiData(load) {
  const [state, setState] = useState({ data: null, error: null, loading: true });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    Promise.resolve()
      .then(load)
      .then(
        (data) => { if (!cancelled) setState({ data, error: null, loading: false }); },
        (err) => { if (!cancelled) setState({ data: null, error: errorText(err), loading: false }); },
      );
    return () => { cancelled = true; };
  }, [load, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { ...state, reload };
}
