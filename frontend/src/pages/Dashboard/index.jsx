// src/pages/Dashboard/index.jsx
import React, { useState, useEffect, useCallback } from 'react';
import {
  Container, Box, Typography, Chip, Tooltip, IconButton,
  Tabs, Tab, Snackbar, Alert, Zoom, Fab,
  useTheme,
} from '@mui/material';
import {
  Timeline as TimelineIcon,
  History as HistoryIcon,
  Assessment as AssessmentIcon,
  PlayArrow as PlayArrowIcon,
  DirectionsRun as RunsIcon,
  TravelExplore as TravelExploreIcon,
  Work as WorkIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
  TrendingUp as StatsIcon,
  Inventory2 as ArtifactsIcon,
} from '@mui/icons-material';

import { ExecutionMonitor } from './components/ExecutionMonitor';
import { DataCollectionMonitor } from './components/DataCollectionMonitor';

import { TabPanel } from './components/TabPanel';
import { StatsCards } from './components/StatsCards';
import { PipelineStatsBar } from './components/PipelineStatsBar';
import { BuilderTab } from './components/BuilderTab';
import { HistoryTab } from './components/HistoryTab';
import { ActiveJobsTab } from './components/ActiveJobsTab';
import { ExecutionLogsTab } from './components/ExecutionLogsTab';
import { PipelineRunsTab } from './components/PipelineRunsTab';
import { ArtifactsTab } from './components/ArtifactsTab';
import { NODE_TO_STAGE } from '../../constants/nodeTypes';
import { SectionBoundary } from '../../components/SectionBoundary';
import { SavePipelineDialog } from './components/SavePipelineDialog';
import { JobDetailsDialog } from './components/JobDetailsDialog';
import { rehydrateJobs } from '../../utils/rehydrateJobs';

import { useWebSocketContext } from '../../context/useWebSocketContext';
import { useStatistics } from '../../hooks/useStatistics';
import { usePipelineHistory } from '../../hooks/usePipelineHistory';
import { useJobs } from '../../hooks/useJobs';
import { usePipelineExecution } from '../../hooks/usePipelineExecution';
import { useCollectionProgress } from '../../hooks/useCollectionProgress';
import { usePersistentState } from '../../hooks/usePersistentState';
import { usePipelineRuns } from '../../hooks/usePipelineRuns';
import { apiService } from '../../services/api';
import { STAGE_DEFINITIONS } from '../../constants/pipelineStages';
import { setBuilderPrefill } from '../../utils/builderPrefill';
import { tabFromSearch, withTab } from '../../navigation/sections';
import { useSearchParams } from 'react-router-dom';

const TABS = [
  { label: 'Pipeline Builder', icon: <TimelineIcon /> },
  { label: 'Pipeline Runs', icon: <RunsIcon /> },
  { label: 'History', icon: <HistoryIcon /> },
  { label: 'Active Jobs', icon: <WorkIcon /> },
  { label: 'Execution Logs', icon: <AssessmentIcon /> },
  { label: 'Artifacts', icon: <ArtifactsIcon /> },
];

const isPlainObject = (v) => v != null && typeof v === 'object' && !Array.isArray(v);
const isStageList = (v) =>
  Array.isArray(v) && v.every((s) => isPlainObject(s) && typeof s.id === 'string' && typeof s.type === 'string');

const Dashboard = () => {
  const theme = useTheme();

  // Single source of truth for connection state — comes from WebSocketProvider
  const { isConnected: wsConnected, subscribe } = useWebSocketContext();

  // Builder state survives a page refresh.
  // The tab is in the URL (?tab=runs) so each sidebar row opens its own tab; the last tab shown is remembered for a
  // bare /dashboard.
  const [storedTab, setStoredTab] = usePersistentState(
    'dashboard.tab', 0, (v) => Number.isInteger(v) && v >= 0 && v < TABS.length
  );
  const [searchParams, setSearchParams] = useSearchParams();
  const urlTab = tabFromSearch(searchParams);
  const currentTab = urlTab >= 0 ? urlTab : storedTab;
  const setCurrentTab = useCallback((index) => {
    setStoredTab(index);
    setSearchParams((prev) => withTab(prev, index), { replace: true });
  }, [setStoredTab, setSearchParams]);
  useEffect(() => {
    if (urlTab < 0) {
      setSearchParams((prev) => withTab(prev, storedTab), { replace: true });
    }
  }, [urlTab, storedTab, setSearchParams]);
  const [pipeline, setPipeline] = usePersistentState('builder.pipeline', [], isStageList);
  // Builder stages of each run, to reopen a run in the builder.
  const [runStages, setRunStages] = usePersistentState('runs.stages', {}, isPlainObject);
  const runs = usePipelineRuns();
  const [saveDialogOpen, setSaveDialogOpen] = useState(false);
  const [jobDetailsDialog, setJobDetailsDialog] = useState(false);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'info',
  });

  const notify = useCallback(
    (message, severity = 'info') => setSnackbar({ open: true, message, severity }),
    []
  );
  const closeSnackbar = useCallback(
    () => setSnackbar((s) => ({ ...s, open: false })),
    []
  );

  const { statistics, loadStatistics } = useStatistics(autoRefresh);
  const { pipelineHistory, saveToHistory, deleteFromHistory } = usePipelineHistory();
  const jobs = useJobs();

  // usePipelineExecution now pulls subscribeToExecution from the context itself,
  // so Dashboard just passes pipeline + setter.
  const execution = usePipelineExecution(pipeline, setPipeline);

  // Live per-scraper status of data collection stages.
  const collection = useCollectionProgress([
    ...pipeline.filter((s) => s.type === 'data_collection').map((s) => s.jobId),
    ...runs.runs.flatMap((r) => (r.steps || []).filter((st) => st.type === 'data_ingestion').map((st) => st.job_id)),
  ]);
  const [hiddenCollectionJob, setHiddenCollectionJob] = useState(null);
  const collectionRunKey = collection.latest
    ? `${collection.latest.jobId}:${collection.latest.snapshot.started_at}`
    : null;
  const collectionSnapshot =
    collection.latest && collectionRunKey !== hiddenCollectionJob
      ? collection.latest.snapshot
      : null;

  // -------------------- WebSocket event subscriptions --------------------
  // The provider already handles connect/disconnect. We only register listeners.
  useEffect(() => {
    const offExec = subscribe('execution_update', (data) => {
      console.log('Execution update received:', data);
      execution.updatePipelineStatus(data);
    });

    const offJob = subscribe('job_update', (data) => {
      console.log('Job update received:', data);
      jobs.updateFromSocket(data);
    });

    return () => {
      offExec();
      offJob();
      // No wsService.disconnect() here — the provider owns the socket lifecycle.
    };
  }, [subscribe, execution.updatePipelineStatus, jobs.updateFromSocket]);

  // -------------------- Handlers --------------------
  const handleRun = useCallback(async () => {
    const result = await execution.run();
    if (result.ok) {
      notify('Pipeline execution started successfully!', 'success');
      if (result.executionId) {
        setRunStages((prev) => {
          // keep the 30 most recent runs
          const entries = Object.entries({ ...prev, [result.executionId]: pipeline }).slice(-30);
          return Object.fromEntries(entries);
        });
      }
      runs.refresh();
      setCurrentTab(1);
    }
    else if (result.reason === 'empty')
      notify('Please add stages to the pipeline first', 'warning');
    else notify('Pipeline execution failed', 'error');
  }, [execution, notify, pipeline, runs, setRunStages, setCurrentTab]);

  const handleSave = useCallback(
    (name) => {
      saveToHistory(pipeline, name);
      notify('Pipeline saved successfully!', 'success');
    },
    [pipeline, saveToHistory, notify]
  );

  const handleViewJobDetails = useCallback(
    (job) => {
      jobs.setSelectedJob(job);
      setJobDetailsDialog(true);
    },
    [jobs]
  );

  const handleCancelJob = useCallback(
    async (id) => {
      try {
        await jobs.cancelJob(id);
        notify('Job cancelled successfully', 'success');
      } catch (err) {
        console.error(err);
        notify('Failed to cancel job', 'error');
      }
    },
    [jobs, notify]
  );

  const handleLoadFromHistory = useCallback(
  async (item) => {
    notify(`Re-registering jobs for "${item.name}"…`, 'info');
    try {
      const rehydrated = await rehydrateJobs(item.stages);
      setPipeline(rehydrated);
      setCurrentTab(0);

      const failed = rehydrated.filter((s) => !s.jobId).length;
      if (failed > 0) {
        notify(
          `Loaded "${item.name}" — ${failed} stage${
            failed > 1 ? 's' : ''
          } failed to register`,
          'warning'
        );
      } else {
        notify(`Loaded "${item.name}"`, 'success');
      }
    } catch (err) {
      console.error(err);
      notify(`Failed to load "${item.name}"`, 'error');
    }
  },
  [setPipeline, notify, setCurrentTab]
);

  const handleScraperControl = useCallback(
    async (jobIdOrNull, scraperId, action) => {
      const jobId = jobIdOrNull || collection.latest?.jobId;
      if (!jobId) return;
      try {
        if (scraperId) await apiService.controlScraper(jobId, scraperId, action);
        else await apiService.controlJob(jobId, action);
        notify(`${scraperId || 'Data collection'}: ${action} requested`, action === 'resume' ? 'success' : 'warning');
      } catch (err) {
        notify(err?.detail || err?.message || `Could not ${action}`, 'error');
      }
    },
    [collection.latest, notify]
  );

  const handleJobControl = useCallback(
    async (jobId, action) => {
      try {
        const res = await apiService.controlJob(jobId, action);
        notify(res?.note || `${action} requested`, action === 'resume' ? 'success' : 'warning');
        jobs.refresh();
      } catch (err) {
        notify(err?.detail || err?.message || `Could not ${action}`, 'error');
      }
    },
    [jobs, notify]
  );

  // Load a run's steps back into the builder (to change settings and re-run).
  const handleOpenRunInBuilder = useCallback(
    async (run) => {
      const saved = runStages[run.execution_id];
      const stages = Array.isArray(saved) && saved.length
        ? saved
        : (run.steps || []).map((step) => {
            const type = NODE_TO_STAGE[step.type] || step.type;
            const def = STAGE_DEFINITIONS.find((d) => d.id === type);
            return {
              id: step.node_id,
              type,
              name: step.name || def?.name || type,
              description: `${def?.name || type} stage`,
              config: step.settings || {},
              color: def?.color,
            };
          });
      notify('Opening run in the builder…', 'info');
      try {
        const rehydrated = await rehydrateJobs(stages.map((s) => ({ ...s, status: 'pending', progress: 0 })));
        setPipeline(rehydrated);
        setCurrentTab(0);
        notify('Loaded into the builder: change settings and run again', 'success');
      } catch (err) {
        notify(`Could not open run: ${err.message}`, 'error');
      }
    },
    [runStages, notify, setPipeline, setCurrentTab]
  );

  // A stopped training step left a checkpoint: start a training step from it in the builder.
  const handleResumeStep = useCallback(
    (step) => {
      const type = NODE_TO_STAGE[step.type] || step.type;
      setBuilderPrefill(type, { ...(step.settings || {}), resume_from: step.outputs.model_path, output_model_path: '' });
      setCurrentTab(0);
      notify('Resume settings are in the builder: add the step and run it', 'info');
    },
    [notify, setCurrentTab]
  );

  // After a refresh (or backend restart) make sure every stage's job still
  // exists on the backend; re-create the ones that don't and sync statuses.
  const reconciled = React.useRef(false);
  useEffect(() => {
    if (reconciled.current || pipeline.length === 0) return;
    reconciled.current = true;
    (async () => {
      let known;
      try {
        known = new Map(((await apiService.listAllJobs(500))?.jobs || []).map((j) => [String(j.id), j]));
      } catch {
        return; // backend down: keep what we have
      }
      const missing = pipeline.filter((s) => !s.jobId || !known.has(String(s.jobId)));
      const fresh = missing.length ? await rehydrateJobs(missing) : [];
      const freshById = new Map(fresh.map((s) => [s.id, s]));
      setPipeline((prev) =>
        prev.map((s) => {
          if (freshById.has(s.id)) return freshById.get(s.id);
          const job = known.get(String(s.jobId));
          return job ? { ...s, status: job.status, progress: job.progress ?? s.progress, error: job.error || null } : s;
        })
      );
      if (missing.length) notify(`Re-registered ${missing.length} stage job(s) with the backend`, 'info');
    })();
  }, [pipeline, setPipeline, notify]);

  // -------------------- Render --------------------
  return (
    <Container maxWidth="xl" sx={{ py: 4, position: 'relative' }}>
      {/* Header */}
      <Box sx={{ mb: 4 }}>
        <Box
          sx={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'flex-start',
            mb: 2,
          }}
        >
          <Box>
            <Typography variant="h4" fontWeight="700" gutterBottom>
              ML Pipeline Builder
            </Typography>
            <Typography variant="body1" color="text.secondary">
              Design, visualize, and execute machine learning pipelines with real-time monitoring
            </Typography>
          </Box>

          <Box sx={{ display: 'flex', gap: 1 }}>
            <Tooltip title="Refresh Statistics">
              <IconButton onClick={loadStatistics} color="primary">
                <StatsIcon />
              </IconButton>
            </Tooltip>

            <Tooltip title="Connection Status">
              <Chip
                icon={wsConnected ? <CheckCircleIcon /> : <ErrorIcon />}
                label={wsConnected ? 'Connected' : 'Disconnected'}
                color={wsConnected ? 'success' : 'error'}
                variant="outlined"
                size="small"
              />
            </Tooltip>
          </Box>
        </Box>

        <StatsCards statistics={statistics} theme={theme} />
        <PipelineStatsBar pipeline={pipeline} theme={theme} />

        <Tabs
          value={currentTab}
          onChange={(_, v) => setCurrentTab(v)}
          sx={{ borderBottom: 1, borderColor: 'divider' }}
        >
          {TABS.map((t) => (
            <Tab
              key={t.label}
              label={t.label === 'Pipeline Runs' && runs.liveCount ? `${t.label} (${runs.liveCount} live)` : t.label}
              icon={t.icon}
              iconPosition="start"
            />
          ))}
        </Tabs>
      </Box>

      <TabPanel value={currentTab} index={0}>
        <SectionBoundary name="Pipeline builder" onReset={() => setPipeline([])} resetLabel="Clear pipeline">
        <BuilderTab
          pipeline={pipeline}
          setPipeline={setPipeline}
          onRun={handleRun}
          onSave={() => setSaveDialogOpen(true)}
          isRunning={execution.isRunning}
          autoRefresh={autoRefresh}
          setAutoRefresh={setAutoRefresh}
          notify={notify}
          runStage={execution.runStage}
        />
        </SectionBoundary>
      </TabPanel>

      <TabPanel value={currentTab} index={1}>
        <SectionBoundary name="Pipeline runs">
          <PipelineRunsTab
            runs={runs.runs}
            error={runs.error}
            refresh={runs.refresh}
            onOpenInBuilder={handleOpenRunInBuilder}
            onResumeStep={handleResumeStep}
            notify={notify}
            collectionByJob={collection.byJob}
            onScraperControl={handleScraperControl}
          />
        </SectionBoundary>
      </TabPanel>

      <TabPanel value={currentTab} index={2}>
        <SectionBoundary name="History">
        <HistoryTab
          pipelineHistory={pipelineHistory}
          onLoad={handleLoadFromHistory}
          onDelete={deleteFromHistory}
          onViewDetails={(item) => {
            setPipeline(item.stages);
            setCurrentTab(0);
          }}
          jobHistory={jobs.jobHistory}
          onViewJobDetails={handleViewJobDetails}
        />
        </SectionBoundary>
      </TabPanel>

      <TabPanel value={currentTab} index={3}>
        <SectionBoundary name="Active jobs">
        <ActiveJobsTab
          activeJobs={jobs.activeJobs}
          statistics={statistics}
          onCancel={handleCancelJob}
          onViewDetails={handleViewJobDetails}
          onControl={handleJobControl}
        />
        </SectionBoundary>
      </TabPanel>

      <TabPanel value={currentTab} index={4}>
        <SectionBoundary name="Execution logs">
          <ExecutionLogsTab executionId={execution.executionId} />
        </SectionBoundary>
      </TabPanel>

      <TabPanel value={currentTab} index={5}>
        <SectionBoundary name="Artifacts">
          <ArtifactsTab />
        </SectionBoundary>
      </TabPanel>

      {/* Dialogs */}
      <SavePipelineDialog
        open={saveDialogOpen}
        onClose={() => setSaveDialogOpen(false)}
        onSave={handleSave}
        stageCount={pipeline.length}
      />
      <JobDetailsDialog
        open={jobDetailsDialog}
        onClose={() => setJobDetailsDialog(false)}
        job={jobs.selectedJob}
        metrics={jobs.jobMetrics}
      />

      {/* Snackbar */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={closeSnackbar}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert severity={snackbar.severity} onClose={closeSnackbar} variant="filled">
          {snackbar.message}
        </Alert>
      </Snackbar>

      {/* FAB */}
      {pipeline.length > 0 && !execution.isRunning && (
        <Zoom in>
          <Fab
            color="primary"
            sx={{ position: 'fixed', bottom: 24, right: 24 }}
            onClick={handleRun}
            title="Execute Pipeline"
          >
            <PlayArrowIcon />
          </Fab>
        </Zoom>
      )}

      {/* Reopen the data collection monitor after it was closed */}
      {currentTab !== 1 && collection.latest && !collectionSnapshot && (
        <Chip
          icon={<TravelExploreIcon />}
          label={`Data collection: ${collection.latest.snapshot.total_collected}/${collection.latest.snapshot.limit}`}
          color={collection.latest.snapshot.state === 'running' ? 'info' : 'default'}
          onClick={() => setHiddenCollectionJob(null)}
          sx={{ position: 'fixed', bottom: 32, right: 96, zIndex: 1000, boxShadow: 3 }}
        />
      )}

      {/* Live monitors: data collection + execution */}
      {/* The runs tab shows these inline, so the floating panel stays out of the way there. */}
      {currentTab !== 1 && (execution.executionId || collectionSnapshot) && (
        <Zoom in>
          <Box
            sx={{
              position: 'fixed',
              bottom: 80,
              right: 24,
              width: { xs: 'calc(100vw - 48px)', sm: 520 },
              // Stay below the 64px app bar: 80px bottom offset + 16px gap.
              maxHeight: 'calc(100vh - 160px)',
              overflowY: 'auto',
              zIndex: 1000,
              display: 'flex',
              flexDirection: 'column',
              gap: 1.5,
              // Keep cards at full height so the panel scrolls; otherwise
              // flex shrinks them and their content is clipped.
              '& > *': { flexShrink: 0 },
              overscrollBehavior: 'contain',
            }}
          >
            <SectionBoundary name="Live monitor">
              {collectionSnapshot && (
                <DataCollectionMonitor
                  snapshot={collectionSnapshot}
                  onClose={() => setHiddenCollectionJob(collectionRunKey)}
                  onControl={(scraperId, action) => handleScraperControl(null, scraperId, action)}
                />
              )}
              {execution.executionId && (
                <ExecutionMonitor executionId={execution.executionId} />
              )}
            </SectionBoundary>
          </Box>
        </Zoom>
      )}
    </Container>
  );
};

export default Dashboard;