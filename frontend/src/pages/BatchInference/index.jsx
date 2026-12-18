// Batch inference (d21 "BatchInference"): batch jobs, a job's live progress, throughput, failures, predicted-class
// histogram and first prediction rows; new job, pause, stop and download the predictions.
import { useCallback, useEffect, useState } from 'react';
import {
  Alert, Box, Button, LinearProgress, Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from '@mui/material';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatTile, StatusDot, ToolbarActions } from '../../components/ui';
import MasterList from '../../components/ui/MasterList';
import PageHeading from '../../components/ui/PageHeading';
import BarChart from '../../components/ui/BarChart';
import { MONO_STACK } from '../../components/Theme';
import { jobDisplayStatus, statusLabel } from '../../components/ui/status';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { errorText } from '../../utils/plannedAction';
import { saveBlob } from '../../utils/download';
import { formatDuration } from '../../utils/format';
import { controlJob, downloadArtifact, getBatchSummary, listBatchJobs, listPredictions } from './api';
import NewBatchJobDialog from './NewBatchJobDialog';

const POLL_MS = 3000;
const LIVE = ['running', 'paused', 'pending'];
const fileName = (uri) => String(uri || '').split('/').pop();
const jobLine = (j) => {
  const status = jobDisplayStatus(j);
  return status === 'failed' && j.error ? `Failed · ${j.error}` : `${statusLabel(status)} · ${Math.round(j.progress || 0)}%`;
};
const jobLabel = (j) => j.name || `batch-${String(j.job_id).slice(0, 4)}`;

function useLiveReload(live, reload) {
  useEffect(() => {
    if (!live) return undefined;
    const timer = setInterval(reload, POLL_MS);
    return () => clearInterval(timer);
  }, [live, reload]);
}

const Predictions = ({ rows, summary }) => {
  const lm = rows.some((r) => r.completion);
  const low = summary.low_confidence_threshold;
  return (
    <>
      <Table size="small" aria-label="Predictions">
        <TableHead>
          <TableRow>
            <TableCell>{summary.unit === 'images' ? 'File' : 'Row'}</TableCell>
            <TableCell>{lm ? 'Completion' : 'Predicted'}</TableCell>
            {!lm && <TableCell align="right">Confidence</TableCell>}
          </TableRow>
        </TableHead>
        <TableBody>
          {rows.map((r) => (
            <TableRow key={r.key}>
              <TableCell sx={{ fontFamily: MONO_STACK, fontSize: 11 }}>{r.key}</TableCell>
              <TableCell sx={{ maxWidth: 320, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                {lm ? r.completion : String(r.predicted ?? '—')}
              </TableCell>
              {!lm && (
                <TableCell align="right" sx={{ color: low && r.confidence < low ? 'warning.main' : 'text.primary' }}>
                  {typeof r.confidence === 'number' ? r.confidence.toFixed(2) : '—'}
                </TableCell>
              )}
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {low !== null && low !== undefined && !lm && (
        <Typography variant="caption" sx={{ display: 'block', px: 2, pt: 1 }}>
          Confidence under {low.toFixed(2)} is shown in orange; {summary.low_confidence_rows.toLocaleString()} rows so far.
        </Typography>
      )}
    </>
  );
};

function JobDetail({ jobId, listPreview, onChanged }) {
  const navigate = useNavigate();
  const [notice, setNotice] = useState(null);
  const summaryLoader = useCallback(() => getBatchSummary(jobId), [jobId]);
  const rowsLoader = useCallback(() => listPredictions(jobId, { limit: 7 }), [jobId]);
  const summary = useApiData(summaryLoader);
  const rows = useApiData(rowsLoader);
  const s = summary.data;
  const live = Boolean(s && LIVE.includes(s.status) && !isPreview(summary.data));
  useLiveReload(live, summary.reload);
  useLiveReload(live, rows.reload);

  const act = async (action) => {
    try {
      await controlJob(jobId, action);
      summary.reload();
      onChanged();
    } catch (err) {
      setNotice(errorText(err));
    }
  };
  const download = async () => {
    try {
      saveBlob(await downloadArtifact(s.predictions_uri), fileName(s.predictions_uri) || 'predictions.jsonl');
    } catch (err) {
      setNotice(errorText(err));
    }
  };

  const running = s?.status === 'running';
  const toolbar = (
    <ToolbarActions>
      <PreviewBadge show={listPreview || isPreview(summary.data) || isPreview(rows.data)} />
      {s && (running || s.status === 'paused') && (
        <>
          <Button size="small" variant="outlined" onClick={() => act(running ? 'pause' : 'resume')}>{running ? 'Pause' : 'Resume'}</Button>
          <Button size="small" variant="outlined" color="error" onClick={() => act('stop')}>Stop</Button>
        </>
      )}
    </ToolbarActions>
  );
  if (summary.error) return <>{toolbar}<Alert severity="error">{summary.error}</Alert></>;
  if (!s) return toolbar;
  const model = s.model_name ? `${s.model_name}${s.model_version ? ` v${s.model_version}` : ''}` : fileName(s.model_uri);
  const classes = Object.entries(s.class_counts || {});
  const unitShort = s.unit === 'images' ? 'img' : s.unit;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, minWidth: 0 }}>
      {toolbar}
      <PageHeading
        title={`${model} → ${s.dataset_name}`}
        subtitle={[`batch-${String(s.job_id).slice(0, 4)}`, `${s.total.toLocaleString()} ${s.unit}`, `batch size ${s.batch_size}`, s.runtime_label]
          .filter(Boolean).join(' · ')}
      />
      {notice && <Alert severity="error" onClose={() => setNotice(null)}>{notice}</Alert>}
      {s.error && <Alert severity="error">{s.error}</Alert>}

      <Panel>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.25, pt: 1.5, mb: 1 }}>
          <StatusDot status={s.status} />
          <Typography variant="caption">{s.processed.toLocaleString()} of {s.total.toLocaleString()} {s.unit}</Typography>
          <Box sx={{ flexGrow: 1 }} />
          <Typography sx={{ fontSize: 12, fontWeight: 600 }}>{Math.round(s.progress)}%</Typography>
        </Box>
        <LinearProgress variant="determinate" value={s.progress} sx={{ height: 8, borderRadius: 4, mb: 1.5 }} />
        <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))' }}>
          <StatTile label="Throughput" value={s.rows_per_second !== null && s.rows_per_second !== undefined ? `${s.rows_per_second} ${unitShort}/s` : '—'} />
          <StatTile label="Time left" value={typeof s.eta_seconds === 'number' ? `≈ ${formatDuration(s.eta_seconds)}` : '—'} />
          <StatTile label="Failed inputs" value={s.failed_inputs.toLocaleString()} hint={s.failed_reason} />
          <StatTile label="Output" value={<Box component="span" sx={{ fontSize: 14 }}>{fileName(s.predictions_uri) || '—'}</Box>}
                    hint="appended as batches finish" />
        </Box>
      </Panel>

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 0.9fr) minmax(0, 1.1fr)' } }}>
        <Panel title="Predicted classes so far"
               actions={<Typography variant="caption">{classes.reduce((a, [, v]) => a + v, 0).toLocaleString()} predictions</Typography>}>
          {classes.length
            ? <BarChart categories={classes.map(([k]) => k)} series={[{ label: 'Predictions', color: 'primary.main', values: classes.map(([, v]) => v) }]}
                        ariaLabel={`Predicted class counts: ${classes.map(([k, v]) => `${k} ${v}`).join(', ')}`} />
            : <Typography variant="body2" color="text.secondary">No class histogram for regression or language models.</Typography>}
        </Panel>
        <Panel title={fileName(s.predictions_uri) || 'Predictions'} bodySx={{ px: 0, pb: 1.5 }}
               actions={<Typography variant="caption">{`first ${(rows.data?.items || []).length} ${(rows.data?.items || []).length === 1 ? 'row' : 'rows'}`}</Typography>}>
          {rows.error && <Typography color="error.main" variant="body2" sx={{ px: 2 }}>{rows.error}</Typography>}
          {rows.data && <Predictions rows={rows.data.items} summary={s} />}
        </Panel>
      </Box>

      <Box sx={{ display: 'flex', gap: 1 }}>
        <Button variant="contained" disabled={!s.predictions_uri} onClick={download}>Download Predictions</Button>
        <Button variant="outlined" onClick={() => navigate('/dashboard?tab=artifacts')}>Open in Artifacts</Button>
      </Box>
    </Box>
  );
}

export default function BatchInference() {
  const [params, setParams] = useSearchParams();
  const [creating, setCreating] = useState(false);
  const list = useApiData(listBatchJobs);
  const jobs = list.data || [];
  const selected = params.get('job') || jobs[0]?.job_id || null;
  const select = (id) => setParams((p) => { const next = new URLSearchParams(p); next.set('job', id); return next; });

  return (
    <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '250px minmax(0, 1fr)' }, maxWidth: 1400 }}>
      {!selected && <ToolbarActions><PreviewBadge show={isPreview(list.data)} /></ToolbarActions>}
      <MasterList
        title="Batch jobs"
        loading={list.loading}
        actions={<Button size="small" onClick={() => setCreating(true)}>New batch job…</Button>}
        items={jobs.map((j) => ({
          id: j.job_id,
          primary: jobLabel(j),
          secondary: <StatusDot status={jobDisplayStatus(j)} size="small" label={jobLine(j)} />,
        }))}
        selectedId={selected}
        onSelect={select}
        empty="No batch jobs yet. Start one with New batch job…"
      />
      {list.error && <Alert severity="error">{list.error}</Alert>}
      {selected && <JobDetail key={selected} jobId={selected} listPreview={isPreview(list.data)} onChanged={list.reload} />}
      <NewBatchJobDialog open={creating} onClose={() => setCreating(false)}
                         onCreated={(id) => { setCreating(false); list.reload(); select(id); }} />
    </Box>
  );
}
