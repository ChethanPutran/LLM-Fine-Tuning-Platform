import { useCallback, useEffect, useState } from 'react';
import {
  Card, CardContent, Box, Typography, Button, FormControl, InputLabel, Select, MenuItem, Chip,
} from '@mui/material';
import { Refresh as RefreshIcon } from '@mui/icons-material';
import { apiService } from '../../../services/api';

const POLL_MS = 3000;

// Server lines look like "2026-12-17T10:00:00+00:00 - [info] [node] message".
const parseLine = (line) => {
  const m = /^(\S+) - \[(\w+)\](?: \[([^\]]*)\])? ?(.*)$/s.exec(line);
  if (!m) return { timestamp: null, level: 'info', node: null, message: line };
  return { timestamp: m[1], level: m[2], node: m[3] || null, message: m[4] };
};

const levelColor = (level) =>
  level === 'error' ? 'error.light' :
  level === 'warning' ? 'warning.light' :
  level === 'success' ? 'success.light' : 'grey.100';

export const ExecutionLogsTab = ({ executionId }) => {
  const [executions, setExecutions] = useState([]);
  const [picked, setPicked] = useState(null);
  const [logs, setLogs] = useState([]);

  // Explicit pick, else the execution started from the builder, else the newest.
  const selected = picked || executionId || executions[0]?.execution_id || null;

  const load = useCallback(async () => {
    try {
      const data = await apiService.listExecutions(30);
      setExecutions(data?.executions || []);
    } catch {
      // keep the last list
    }
    if (!selected) return;
    try {
      const result = await apiService.getExecutionLogs(selected, null, 500);
      setLogs((result?.logs || []).map(parseLine));
    } catch {
      setLogs([]);
    }
  }, [selected]);

  useEffect(() => {
    const first = setTimeout(load, 0);
    const timer = setInterval(load, POLL_MS);
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [load]);

  const current = executions.find((e) => e.execution_id === selected);

  return (
    <Card>
      <CardContent>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2, gap: 2 }}>
          <Typography variant="h6">Execution Logs</Typography>
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
            <FormControl size="small" sx={{ minWidth: 340 }} disabled={executions.length === 0}>
              <InputLabel>Execution</InputLabel>
              <Select
                label="Execution"
                value={executions.some((e) => e.execution_id === selected) ? selected : ''}
                onChange={(e) => setPicked(e.target.value)}
              >
                {executions.map((e) => (
                  <MenuItem key={e.execution_id} value={e.execution_id}>
                    {e.pipeline_name} · {e.started_at ? new Date(e.started_at).toLocaleTimeString() : ''} · {e.status}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            {current && (
              <Chip
                size="small"
                label={current.status}
                color={current.status === 'completed' ? 'success' : current.status === 'failed' ? 'error' : 'info'}
              />
            )}
            <Button size="small" onClick={load} startIcon={<RefreshIcon />}>Refresh</Button>
          </Box>
        </Box>

        {current?.error && (
          <Typography color="error" variant="body2" sx={{ mb: 1 }}>{current.error}</Typography>
        )}

        {logs.length === 0 ? (
          <Typography color="text.disabled" textAlign="center" py={4}>
            {executions.length === 0
              ? 'No executions yet. Run a pipeline to see logs here.'
              : 'No log lines for this execution yet.'}
          </Typography>
        ) : (
          <Box
            sx={{
              maxHeight: 500, overflow: 'auto', bgcolor: 'grey.900',
              color: 'grey.100', p: 2, borderRadius: 1,
              fontFamily: 'monospace', fontSize: '12px',
            }}
          >
            {logs.map((log, idx) => (
              <Box key={idx} sx={{ mb: 0.5, color: levelColor(log.level), whiteSpace: 'pre-wrap' }}>
                <Box component="span" sx={{ color: 'grey.500' }}>
                  [{log.timestamp ? new Date(log.timestamp).toLocaleTimeString() : '--'}]
                </Box>{' '}
                {log.node && <Box component="span" sx={{ color: 'info.light' }}>[{log.node}] </Box>}
                {log.message}
              </Box>
            ))}
          </Box>
        )}
      </CardContent>
    </Card>
  );
};
