// Recent pipeline runs from GET /pipelines/executions, polled while mounted.
import { useCallback, useEffect, useState } from 'react';
import { apiService } from '../services/api';

const POLL_MS = 2000;
export const LIVE_RUN_STATES = new Set(['created', 'pending', 'validating', 'running', 'paused']);

export const usePipelineRuns = () => {
  const [runs, setRuns] = useState([]);
  const [error, setError] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const data = await apiService.listExecutions(30);
      setRuns(Array.isArray(data?.executions) ? data.executions : []);
      setError(null);
    } catch (err) {
      setError(err?.message || err?.detail || 'Backend unreachable');
    }
  }, []);

  useEffect(() => {
    const first = setTimeout(refresh, 0);
    const timer = setInterval(refresh, POLL_MS);
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [refresh]);

  const liveCount = runs.filter((r) => LIVE_RUN_STATES.has(r.status)).length;
  return { runs, error, refresh, liveCount };
};
