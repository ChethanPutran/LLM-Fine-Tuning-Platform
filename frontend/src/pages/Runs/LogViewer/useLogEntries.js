// The log lines on screen for one run, step and level filter: the newest page first, earlier pages on demand, new
// lines appended while following, and a page around a line when a search match lies outside what is loaded.
import { useCallback, useEffect, useRef, useState } from 'react';
import { getLogEntries } from '../api';
import { errorText } from '../../../hooks/useApiData';

const TAIL = `b${Number.MAX_SAFE_INTEGER}`;
const MAX_LINES = 5000;
const FOLLOW_MS = 2000;

export default function useLogEntries(runId, nodeId, levels, { follow, jumpTo }) {
  const key = `${runId}|${nodeId || ''}|${levels || ''}|${jumpTo || ''}`;
  const [state, setState] = useState({ key: null, items: [], prev: null, total: 0, error: null });
  const stateRef = useRef(state);
  useEffect(() => { stateRef.current = state; }, [state]);

  useEffect(() => {
    if (!runId) return undefined;
    let cancelled = false;
    getLogEntries(runId, { nodeId, levels, ...(jumpTo ? { around: jumpTo } : { cursor: TAIL }) })
      .then((page) => {
        if (!cancelled) setState({ key, items: page.items || [], prev: page.prev_cursor, total: page.total, error: null });
      })
      .catch((err) => { if (!cancelled) setState({ key, items: [], prev: null, total: 0, error: errorText(err) }); });
    return () => { cancelled = true; };
  }, [runId, nodeId, levels, jumpTo, key]);

  useEffect(() => {
    if (!follow || !runId) return undefined;
    const timer = setInterval(async () => {
      const current = stateRef.current;
      if (current.key !== key) return;
      const last = current.items.at(-1)?.line;
      let page;
      try {
        page = await getLogEntries(runId, { nodeId, levels, cursor: last ? `a${last}` : TAIL });
      } catch {
        return; // keep what is shown; the next tick tries again
      }
      if (!page?.items?.length) return;
      setState((s) => (s.key !== key ? s : {
        ...s, items: [...s.items, ...page.items].slice(-MAX_LINES), total: page.total,
      }));
    }, FOLLOW_MS);
    return () => clearInterval(timer);
  }, [follow, runId, nodeId, levels, key]);

  const loadEarlier = useCallback(async () => {
    const current = stateRef.current;
    if (!current.prev) return;
    try {
      const page = await getLogEntries(runId, { nodeId, levels, cursor: current.prev });
      setState((s) => (s.key !== current.key ? s : { ...s, items: [...page.items, ...s.items], prev: page.prev_cursor }));
    } catch (err) {
      setState((s) => ({ ...s, error: errorText(err) }));
    }
  }, [runId, nodeId, levels]);

  const ready = state.key === key;
  return {
    items: ready ? state.items : [],
    total: ready ? state.total : 0,
    hasEarlier: ready && Boolean(state.prev),
    error: ready ? state.error : null,
    loading: Boolean(runId) && !ready,
    loadEarlier,
  };
}
