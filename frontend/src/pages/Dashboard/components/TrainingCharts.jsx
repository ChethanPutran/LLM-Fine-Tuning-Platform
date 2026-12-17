// Live training curves for a pipeline step, from the step's `metric_series` (backend
// core/pipeline_engine/metric_series.py: points keyed by `step` with canonical names).
// Two charts, never one with two y-axes: loss (train vs validation) and the task metric.

import React, { useState } from 'react';
import { Box, Button, Stack, Typography, useTheme } from '@mui/material';
import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';

// Categorical slots 1 and 2 of the validated reference palette (light / dark steps).
const SERIES_COLORS = {
  light: { train: '#257de0', validation: '#f47230' },
  dark: { train: '#338ced', validation: '#e76624' },
};

const LOSS_SERIES = [
  { key: 'train_loss', name: 'Train loss', role: 'train' },
  { key: 'val_loss', name: 'Validation loss', role: 'validation' },
];

// The first one present is charted on its own axis.
const TASK_METRICS = [
  { key: 'val_accuracy', name: 'Validation accuracy' },
  { key: 'val_r2', name: 'Validation R²' },
  { key: 'val_perplexity', name: 'Validation perplexity' },
];

const fmt = (v) => {
  if (typeof v !== 'number') return '';
  const a = Math.abs(v);
  if (a !== 0 && (a < 0.001 || a >= 1e5)) return v.toExponential(2);
  return Number(v.toFixed(a < 1 ? 4 : 3)).toString();
};

const has = (series, key) => series.some((p) => typeof p[key] === 'number');

const ChartFrame = ({ title, children }) => (
  <Box sx={{ flex: 1, minWidth: 240 }}>
    <Typography variant="caption" color="text.secondary">{title}</Typography>
    <Box sx={{ height: 170 }}>
      <ResponsiveContainer width="100%" height="100%">{children}</ResponsiveContainer>
    </Box>
  </Box>
);

const axisProps = (theme) => ({
  stroke: theme.palette.divider,
  tick: { fontSize: 11, fill: theme.palette.text.secondary },
  tickLine: false,
});

const tooltipProps = (theme) => ({
  formatter: (value, name) => [fmt(value), name],
  labelFormatter: (step) => `Step ${step}`,
  contentStyle: {
    background: theme.palette.background.paper,
    border: `1px solid ${theme.palette.divider}`,
    borderRadius: 6,
    fontSize: 12,
    color: theme.palette.text.primary,
  },
  cursor: { stroke: theme.palette.text.secondary, strokeDasharray: '3 3' },
});

// Sparse series (validation, once per epoch or eval) get visible markers.
const lineProps = (series, key, color) => {
  const sparse = series.filter((p) => typeof p[key] === 'number').length < series.length / 2;
  return {
    type: 'monotone', dataKey: key, stroke: color, strokeWidth: 2, connectNulls: true,
    isAnimationActive: false, dot: sparse ? { r: 4, strokeWidth: 2, fill: color } : false,
    activeDot: { r: 5 },
  };
};

const SeriesTable = ({ series, columns }) => (
  <Box sx={{ maxHeight: 200, overflow: 'auto', mt: 1, border: 1, borderColor: 'divider', borderRadius: 1 }}>
    <Box component="table" sx={{ width: '100%', borderCollapse: 'collapse', fontSize: 12,
      '& th, & td': { px: 1, py: 0.25, textAlign: 'right', whiteSpace: 'nowrap' },
      '& th': { position: 'sticky', top: 0, bgcolor: 'background.paper', fontWeight: 500 } }}>
      <thead>
        <tr><th>Step</th>{columns.map((c) => <th key={c.key}>{c.name}</th>)}</tr>
      </thead>
      <tbody>
        {series.map((p) => (
          <tr key={p.step}>
            <td>{p.step}</td>
            {columns.map((c) => <td key={c.key}>{fmt(p[c.key])}</td>)}
          </tr>
        ))}
      </tbody>
    </Box>
  </Box>
);

export const TrainingCharts = ({ series }) => {
  const theme = useTheme();
  const [view, setView] = useState('chart');
  const losses = LOSS_SERIES.filter((s) => has(series || [], s.key));
  if (!series || series.length < 2 || losses.length === 0) return null;
  const colors = SERIES_COLORS[theme.palette.mode === 'dark' ? 'dark' : 'light'];
  const metric = TASK_METRICS.find((m) => has(series, m.key));
  const columns = [...losses, ...(metric ? [metric] : [])];

  return (
    <Box sx={{ mt: 1 }}>
      <Stack direction="row" spacing={1} alignItems="center">
        <Typography variant="caption" color="text.secondary" sx={{ flexGrow: 1 }}>
          Training curves · {series.length} points
        </Typography>
        <Button size="small" onClick={() => setView(view === 'chart' ? 'table' : 'chart')}>
          {view === 'chart' ? 'Table' : 'Chart'}
        </Button>
        <Button size="small" onClick={() => setView(view === 'hidden' ? 'chart' : 'hidden')}>
          {view === 'hidden' ? 'Show' : 'Hide'}
        </Button>
      </Stack>
      {view === 'table' && <SeriesTable series={series} columns={columns} />}
      {view === 'chart' && (
        <Stack direction="row" spacing={2} useFlexGap flexWrap="wrap" aria-label="Training curves">
          <ChartFrame title="Loss">
            <LineChart data={series} margin={{ top: 6, right: 12, bottom: 0, left: 0 }}>
              <CartesianGrid vertical={false} stroke={theme.palette.divider} />
              <XAxis dataKey="step" type="number" domain={['dataMin', 'dataMax']} {...axisProps(theme)} />
              <YAxis width={48} tickFormatter={fmt} domain={['auto', 'auto']} {...axisProps(theme)} />
              <Tooltip {...tooltipProps(theme)} />
              {losses.length > 1 && (
                <Legend
                  iconType="plainline"
                  wrapperStyle={{ fontSize: 12 }}
                  formatter={(name) => <span style={{ color: theme.palette.text.secondary }}>{name}</span>}
                />
              )}
              {losses.map((s) => (
                <Line key={s.key} name={s.name} {...lineProps(series, s.key, colors[s.role])} />
              ))}
            </LineChart>
          </ChartFrame>
          {metric && (
            <ChartFrame title={metric.name}>
              <LineChart data={series} margin={{ top: 6, right: 12, bottom: 0, left: 0 }}>
                <CartesianGrid vertical={false} stroke={theme.palette.divider} />
                <XAxis dataKey="step" type="number" domain={['dataMin', 'dataMax']} {...axisProps(theme)} />
                <YAxis width={48} tickFormatter={fmt} domain={['auto', 'auto']} {...axisProps(theme)} />
                <Tooltip {...tooltipProps(theme)} />
                <Line name={metric.name} {...lineProps(series, metric.key, colors.validation)} />
              </LineChart>
            </ChartFrame>
          )}
        </Stack>
      )}
    </Box>
  );
};
