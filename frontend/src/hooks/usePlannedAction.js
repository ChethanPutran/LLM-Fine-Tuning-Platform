// A screen action (create, run, delete, ...) with its notice and busy state, on top of utils/plannedAction.js: a
// planned endpoint answers with its contract example, so the notice says the action did not happen.
import { useCallback, useState } from 'react';
import { PLANNED_ACTION_TEXT, runAction } from '../utils/plannedAction';

export const PLANNED_NOTICE = PLANNED_ACTION_TEXT;

export default function usePlannedAction() {
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);

  /** Calls `action()`; on a real answer shows `done` (text, or a function of the result) and returns the result (true
   * for an empty one); null when it did not happen. */
  const run = useCallback(async (action, done) => {
    setBusy(true);
    const { severity, text, data } = await runAction(action, done);
    setBusy(false);
    if (text) setNotice({ severity, text });
    if (severity !== 'success') return null;
    // An empty answer (204) still means it worked.
    return data === undefined || data === null || data === '' ? true : data;
  }, []);

  const clear = useCallback(() => setNotice(null), []);
  return { notice, busy, run, clear };
}
