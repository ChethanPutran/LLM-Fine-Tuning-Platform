// Small helpers shared by the Model Studio sub-screens.
import { useEffect, useState } from 'react';
import { isPreview } from '../../../../services/contractPreview';

/** Shown when an action reached a planned endpoint: never pretend it worked (UI brief, rule 5). */
export const PLANNED_NOTICE = 'Not available yet: the backend for this action is planned.';

export const errorText = (err) => {
  const detail = err?.detail;
  if (Array.isArray(detail) && detail.length) return detail[0].msg || JSON.stringify(detail[0]);
  return detail || err?.message || String(err);
};

/**
 * Load data with `fn` whenever `key` changes: `{data, error, loading, preview}`. A null `key` loads nothing.
 * `fn` is read at that moment; `key` must capture everything it depends on.
 */
export function useLoad(fn, key) {
  const [state, setState] = useState({ key: undefined, data: null, error: null });
  useEffect(() => {
    if (key === null) return undefined;
    let alive = true;
    Promise.resolve()
      .then(fn)
      .then((data) => alive && setState({ key, data, error: null }))
      .catch((err) => alive && setState({ key, data: null, error: errorText(err) }));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  const current = state.key === key;
  return {
    data: current ? state.data : null,
    error: current ? state.error : null,
    loading: key !== null && !current,
    preview: current && isPreview(state.data),
    setData: (data) => setState((s) => ({ ...s, data })),
  };
}

/** Readable counts: 1840000 -> "1.84 M". */
export const formatCount = (n) => {
  if (n == null || Number.isNaN(Number(n))) return '—';
  const v = Number(n);
  if (Math.abs(v) >= 1e9) return `${(v / 1e9).toFixed(2)} B`;
  if (Math.abs(v) >= 1e6) return `${(v / 1e6).toFixed(2)} M`;
  if (Math.abs(v) >= 1e4) return `${(v / 1e3).toFixed(1)} k`;
  return v.toLocaleString();
};

/** "[8, 197, 768]" */
export const shapeText = (shape) => (Array.isArray(shape) ? `[${shape.join(', ')}]` : String(shape ?? ''));

/** "2 errors", "1 warning" */
export const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
