// src/hooks/useCollectionProgress.js
//
// Live status of data collection jobs: every scraper's state, current
// activity and document counts. Fed by `collection_progress` WebSocket
// messages; the last known status is fetched over REST for each job id
// (e.g. after a page refresh).

import { useEffect, useMemo, useState } from 'react';
import { useWebSocketContext } from '../context/useWebSocketContext';
import { apiService } from '../services/api';

// Returns the next state with `snapshot` stored for `jobId`, ignoring
// stale snapshots that arrive out of order.
const withSnapshot = (prev, jobId, executionId, nodeId, snapshot) => {
  if (!jobId || !snapshot) return prev;
  const current = prev[jobId];
  if (
    current &&
    current.snapshot.started_at === snapshot.started_at &&
    current.snapshot.elapsed_seconds > snapshot.elapsed_seconds
  ) {
    return prev;
  }
  return {
    ...prev,
    [jobId]: { jobId, executionId, nodeId, snapshot, receivedAt: Date.now() },
  };
};

export const useCollectionProgress = (jobIds = []) => {
  const { subscribe } = useWebSocketContext();
  // jobId -> { jobId, executionId, nodeId, snapshot, receivedAt }
  const [byJob, setByJob] = useState({});

  useEffect(() => {
    const off = subscribe('collection_progress', (msg) => {
      setByJob((prev) => withSnapshot(prev, msg?.job_id, msg?.execution_id, msg?.node_id, msg?.data));
    });
    return off;
  }, [subscribe]);

  const idsKey = jobIds.filter(Boolean).join(',');
  useEffect(() => {
    let cancelled = false;
    idsKey.split(',').filter(Boolean).forEach(async (jobId) => {
      try {
        const res = await apiService.getDataCollectionProgress(jobId);
        if (!cancelled && res?.collection) {
          setByJob((prev) => (prev[jobId] ? prev : withSnapshot(prev, jobId, null, null, res.collection)));
        }
      } catch {
        // Job not started yet or unknown: nothing to show.
      }
    });
    return () => {
      cancelled = true;
    };
  }, [idsKey]);

  const latest = useMemo(() => {
    const entries = Object.values(byJob);
    if (!entries.length) return null;
    return entries.reduce((a, b) => (b.receivedAt > a.receivedAt ? b : a));
  }, [byJob]);

  return { byJob, latest };
};
