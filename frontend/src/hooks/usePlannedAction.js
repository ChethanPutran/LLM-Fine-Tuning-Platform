// Run a screen action (create, run, delete, ...) and say what happened. A planned endpoint answers with its contract
// example (marked isPreview): the action did not happen, so the notice says so instead of reporting success.
import { useCallback, useState } from 'react';
import { isPreview } from '../services/contractPreview';
import { errorText } from './useApiData';

export const PLANNED_NOTICE = 'Not available yet: the backend for this action is planned.';

export default function usePlannedAction() {
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);

  /** Calls `action()`; on a real answer shows `done` (text, or a function of the result) and returns the result (true
   * for an empty one); null when it did not happen. */
  const run = useCallback(async (action, done) => {
    setBusy(true);
    try {
      const result = await action();
      if (isPreview(result)) {
        setNotice({ severity: 'info', text: PLANNED_NOTICE });
        return null;
      }
      const text = typeof done === 'function' ? done(result) : done;
      if (text) setNotice({ severity: 'success', text });
      // An empty answer (204) still means it worked.
      return result === undefined || result === null || result === '' ? true : result;
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
      return null;
    } finally {
      setBusy(false);
    }
  }, []);

  const clear = useCallback(() => setNotice(null), []);
  return { notice, busy, run, clear };
}
