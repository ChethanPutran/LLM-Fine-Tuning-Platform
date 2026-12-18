// The Logs screen (d21 "Logs", /dashboard?tab=logs): a run's structured log per step, with a level filter, search with
// match navigation, live follow, wrapping and download. Served by the run log endpoints of api/routes/pipeline.py.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  Alert, Box, Button, FormControlLabel, IconButton, InputAdornment, LinearProgress, Paper, Switch, TextField,
  ToggleButton, ToggleButtonGroup, Tooltip, Typography,
} from '@mui/material';
import { Download, KeyboardArrowDown, KeyboardArrowUp, Search } from '@mui/icons-material';
import { StatusDot, ToolbarActions } from '../../../components/ui';
import useApiData from '../../../hooks/useApiData';
import { LIVE_RUN_STATES } from '../../../hooks/usePipelineRuns';
import { downloadLogs, getLogSummary, listRuns, searchLogs } from '../api';
import LogStepList from './LogStepList';
import LogLines from './LogLines';
import useLogEntries from './useLogEntries';

// Values of the API's `levels` parameter (api/run_logs.py LogLevel); the labels are the screen's.
const LEVELS = [
  { value: '', label: 'All' },
  { value: 'info', label: 'Info' },
  { value: 'warning', label: 'Warning' },
  { value: 'error', label: 'Error' },
];
const REFRESH_MS = 5000;

const plural = (n, word) => `${n.toLocaleString()} ${word}${n === 1 ? '' : 's'}`;

export default function LogsView({ executionId }) {
  const loadRuns = useCallback(() => listRuns(50), []);
  const runs = useApiData(loadRuns);
  const runList = useMemo(() => runs.data || [], [runs.data]);
  const [picked, setPicked] = useState({ runId: null, nodeId: null });
  const runId = picked.runId || executionId || runList[0]?.execution_id || null;
  const run = runList.find((r) => r.execution_id === runId) || null;
  const nodeId = picked.runId === runId ? picked.nodeId : null;
  const live = LIVE_RUN_STATES.has(run?.status);

  const [level, setLevel] = useState('');
  const [followChoice, setFollowChoice] = useState(null);
  const follow = followChoice ?? live;
  const [wrap, setWrap] = useState(false);
  const [query, setQuery] = useState('');
  const [q, setQ] = useState('');
  const [match, setMatch] = useState({ key: null, index: 0 });
  const [jumpTo, setJumpTo] = useState(null);
  const [downloadError, setDownloadError] = useState(null);
  const boxRef = useRef(null);

  useEffect(() => {
    const t = setTimeout(() => setQ(query.trim().length >= 2 ? query.trim() : ''), 300);
    return () => clearTimeout(t);
  }, [query]);

  const loadSummary = useCallback(() => (runId ? getLogSummary(runId) : Promise.resolve([])), [runId]);
  const summary = useApiData(loadSummary);
  const { reload: reloadRuns } = runs;
  const { reload: reloadSummary } = summary;
  useEffect(() => {
    if (!follow) return undefined;
    const t = setInterval(() => { reloadRuns(); reloadSummary(); }, REFRESH_MS);
    return () => clearInterval(t);
  }, [follow, reloadRuns, reloadSummary]);

  const counts = useMemo(() => Object.fromEntries((summary.data || []).map((s) => [s.node_id, s])), [summary.data]);
  const entries = useLogEntries(runId, nodeId, level, { follow: follow && !jumpTo, jumpTo });

  const loadSearch = useCallback(
    () => (runId && q ? searchLogs(runId, q, { nodeId, levels: level }) : Promise.resolve(null)),
    [runId, q, nodeId, level],
  );
  const search = useApiData(loadSearch);
  const matchLines = useMemo(() => search.data?.lines || [], [search.data]);
  const matchIndex = match.key === search.data ? match.index : 0;
  const currentLine = matchLines.length ? matchLines[Math.min(matchIndex, matchLines.length - 1)] : null;
  const matchSet = useMemo(() => new Set(matchLines), [matchLines]);

  const goTo = (index) => {
    const next = (index + matchLines.length) % matchLines.length;
    setMatch({ key: search.data, index: next });
    const line = matchLines[next];
    if (!entries.items.some((l) => l.line === line)) setJumpTo(line);
  };

  // Keep the current match in view; while following without a match, stay at the bottom.
  useEffect(() => {
    if (currentLine != null) {
      document.getElementById(`log-line-${currentLine}`)?.scrollIntoView({ block: 'center' });
    } else if (follow && boxRef.current) {
      boxRef.current.scrollTop = boxRef.current.scrollHeight;
    }
  }, [currentLine, entries.items, follow]);

  const pickRun = (id) => { setPicked({ runId: id, nodeId: null }); setJumpTo(null); setFollowChoice(null); };
  const pickStep = (id) => { setPicked({ runId, nodeId: id }); setJumpTo(null); };
  const stepName = (id) => run?.steps?.find((s) => s.node_id === id)?.name || id;

  const shown = nodeId ? counts[nodeId] : Object.values(counts).reduce(
    (sum, c) => ({ lines: sum.lines + c.lines, warnings: sum.warnings + c.warnings, errors: sum.errors + c.errors }),
    { lines: 0, warnings: 0, errors: 0 },
  );

  const download = async () => {
    setDownloadError(null);
    try {
      await downloadLogs(runId, nodeId);
    } catch (err) {
      setDownloadError(err?.detail || err?.message || 'Download failed');
    }
  };

  return (
    <>
      <ToolbarActions>
        <ToggleButtonGroup size="small" exclusive value={level} onChange={(_, v) => { if (v !== null) { setLevel(v); setJumpTo(null); } }} aria-label="Level">
          {LEVELS.map((l) => <ToggleButton key={l.value} value={l.value} sx={{ py: 0.25, px: 1, fontSize: 12 }}>{l.label}</ToggleButton>)}
        </ToggleButtonGroup>
        <TextField
          size="small"
          placeholder="Search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter' && matchLines.length) goTo(matchIndex + (e.shiftKey ? -1 : 1)); }}
          sx={{ width: 260, '& .MuiInputBase-root': { height: 30, fontSize: 13 } }}
          slotProps={{
            input: {
              startAdornment: <InputAdornment position="start"><Search sx={{ fontSize: 16 }} /></InputAdornment>,
              endAdornment: q ? (
                <InputAdornment position="end" sx={{ gap: 0.25 }}>
                  <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                    {matchLines.length ? `${matchIndex + 1} of ${matchLines.length}${search.data?.truncated ? '+' : ''}` : 'no match'}
                  </Typography>
                  <IconButton size="small" aria-label="Previous match" disabled={!matchLines.length} onClick={() => goTo(matchIndex - 1)}><KeyboardArrowUp sx={{ fontSize: 16 }} /></IconButton>
                  <IconButton size="small" aria-label="Next match" disabled={!matchLines.length} onClick={() => goTo(matchIndex + 1)}><KeyboardArrowDown sx={{ fontSize: 16 }} /></IconButton>
                </InputAdornment>
              ) : null,
            },
          }}
        />
        <FormControlLabel
          control={<Switch size="small" checked={follow} onChange={(e) => { setFollowChoice(e.target.checked); if (e.target.checked) setJumpTo(null); }} />}
          label="Follow"
          slotProps={{ typography: { fontSize: 12 } }}
          sx={{ mr: 0 }}
        />
        <Tooltip title={nodeId ? 'Download this step’s log' : 'Download the run’s log'}>
          <span>
            <Button variant="outlined" size="small" startIcon={<Download />} disabled={!runId} onClick={download}>Download</Button>
          </span>
        </Tooltip>
      </ToolbarActions>

      {(runs.error || downloadError) && (
        <Alert severity="error" sx={{ mb: 1.5 }} onClose={downloadError ? () => setDownloadError(null) : undefined}>
          {runs.error || downloadError}
        </Alert>
      )}

      <Paper variant="outlined" sx={{ display: 'flex', height: 'calc(100vh - 100px)', minHeight: 420, overflow: 'hidden', borderRadius: '10px' }}>
        <LogStepList runs={runList} run={run} onPickRun={pickRun} nodeId={nodeId} onPickStep={pickStep} counts={counts} />
        <Box sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
          {(entries.loading || runs.loading) && <LinearProgress sx={{ height: 2 }} />}
          {entries.error && <Alert severity="warning" sx={{ m: 1 }}>{entries.error}</Alert>}
          {!runs.loading && !runList.length ? (
            <Typography color="text.secondary" sx={{ p: 3 }}>No runs yet. Logs appear here once a pipeline runs.</Typography>
          ) : (
            <LogLines
              items={entries.items}
              query={q}
              matches={matchSet}
              currentLine={currentLine}
              wrap={wrap}
              hasEarlier={entries.hasEarlier}
              onLoadEarlier={entries.loadEarlier}
              boxRef={boxRef}
              showStep={!nodeId}
              stepName={stepName}
            />
          )}
          <Box sx={{ height: 30, flexShrink: 0, borderTop: 1, borderColor: 'divider', display: 'flex', alignItems: 'center', gap: 1.75, px: 2, fontSize: 11, color: 'text.secondary' }}>
            {follow && live && <StatusDot status="running" label="Streaming" size="small" />}
            {shown && <span>{plural(shown.lines, 'line')}</span>}
            {shown && <span>{plural(shown.warnings, 'warning')} · {plural(shown.errors, 'error')}</span>}
            {jumpTo && <Button size="small" sx={{ fontSize: 11 }} onClick={() => setJumpTo(null)}>Back to the latest lines</Button>}
            <Box sx={{ flexGrow: 1 }} />
            <FormControlLabel
              control={<Switch size="small" checked={wrap} onChange={(e) => setWrap(e.target.checked)} />}
              label="Wrap lines"
              slotProps={{ typography: { fontSize: 11 } }}
              sx={{ mr: 0 }}
            />
            <span>Times: local</span>
          </Box>
        </Box>
      </Paper>
    </>
  );
}
