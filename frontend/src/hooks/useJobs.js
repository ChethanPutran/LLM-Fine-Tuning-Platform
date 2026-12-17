import { useState, useCallback, useEffect } from 'react';
import { apiService } from '../services/api';

const ACTIVE = new Set(['pending', 'queued', 'running', 'paused']);
const POLL_MS = 3000;

// Jobs come from GET /jobs (every job the orchestrator knows about), polled
// every few seconds: Active Jobs shows the unfinished ones, History the rest.
export const useJobs = () => {
  const [jobs, setJobs] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);
  const [jobMetrics, setJobMetrics] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const data = await apiService.listAllJobs(100);
      setJobs(data?.jobs || []);
    } catch {
      // Backend unreachable: keep the last list.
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

  // A job update over the WebSocket means something changed: refetch now.
  const updateFromSocket = useCallback(() => {
    refresh();
  }, [refresh]);

  const cancelJob = useCallback(
    async (jobId) => {
      const job = jobs.find((j) => j.id === jobId);
      if (job?.type === 'data_collection') await apiService.cancelDataCollectionJob(jobId);
      else await apiService.cancelTrainingJob(jobId);
      refresh();
    },
    [jobs, refresh]
  );

  const activeJobs = jobs.filter((j) => ACTIVE.has(j.status));
  const jobHistory = jobs.filter((j) => !ACTIVE.has(j.status));

  return {
    activeJobs,
    jobHistory,
    allJobs: jobs,
    selectedJob,
    setSelectedJob,
    jobMetrics,
    setJobMetrics,
    updateFromSocket,
    cancelJob,
    refresh,
  };
};
