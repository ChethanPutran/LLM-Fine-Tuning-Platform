// Compare runs (/compare?runs=<id>,<id>,...): one metric's curves per run, final metrics against the first run
// (planned GET /pipelines/executions/{id}/compare) and the step settings that differ (from the stored runs).
import { useState } from 'react';
import { Alert, Box, Button, Checkbox, Chip, FormControlLabel, LinearProgress, Typography } from '@mui/material';
import { useSearchParams } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../../components/ui';
import ComparisonTable from '../../../components/ui/ComparisonTable';
import ToolbarSelect from '../../../components/ui/ToolbarSelect';
import XYChart from '../../../components/ui/XYChart';
import useApiData from '../../../hooks/useApiData';
import { isPreview } from '../../../services/contractPreview';
import { formatTime } from '../../../utils/format';
import { saveBlob } from '../../../utils/saveBlob';
import { compareRuns, getMetrics, listRuns } from '../api';

const COLORS = ['primary', 'warning', 'secondary', 'success', 'info'];
const MAX_RUNS = 5;

const show = (v) => (v === undefined ? '—' : typeof v === 'object' && v !== null ? JSON.stringify(v) : String(v));
const shortId = (id) => String(id).slice(0, 8);

/** Every step setting of a run as 'Step · key' → value. */
const flatSettings = (run) => Object.fromEntries((run.steps || []).flatMap((s) =>
  Object.entries(s.settings || {}).map(([k, v]) => [`${s.name} · ${k}`, show(v)])));

const csvCell = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;

export default function Compare() {
  const [params, setParams] = useSearchParams();
  const runs = useApiData(() => listRuns(100), 'runs');
  const all = runs.data || [];
  const fromUrl = (params.get('runs') || '').split(',').filter(Boolean);
  const ids = fromUrl.length ? fromUrl : all.filter((r) => r.status === 'completed').slice(0, 3).map((r) => r.execution_id);
  const chosen = ids.map((id) => all.find((r) => r.execution_id === id)).filter(Boolean);
  const key = ids.join(',');
  const setIds = (next) => setParams({ runs: next.join(',') });

  const metrics = useApiData(() => Promise.all(ids.map((id) => getMetrics(id).catch(() => null))), `m|${key}`);
  const finals = useApiData(
    () => (ids.length > 1 ? Promise.all(ids.slice(1).map((id) => compareRuns(ids[0], id))) : null),
    `c|${key}`,
  );
  const [metricChoice, setMetric] = useState(null);
  const [onlyDiff, setOnlyDiff] = useState(true);

  // Metric series per run: the first step that reported the chosen metric.
  const seriesOf = (data, name) => Object.values(data?.metrics || {}).find((m) => Array.isArray(m?.[name]))?.[name] || [];
  const metricNames = [...new Set((metrics.data || []).flatMap((d) => Object.values(d?.metrics || {}).flatMap((m) => Object.keys(m || {}))))]
    .filter((n) => n !== 'epoch').sort();
  const metric = metricChoice && metricNames.includes(metricChoice) ? metricChoice : metricNames.find((n) => n.startsWith('val_')) || metricNames[0];

  const columns = chosen.map((r) => ({ key: r.execution_id, label: `${r.pipeline_name} · ${shortId(r.execution_id)}` }));
  const finalRows = [];
  (finals.data || []).forEach((cmp, i) => {
    cmp.metrics.forEach((m) => {
      let row = finalRows.find((x) => x.key === m.name);
      if (!row) { row = { key: m.name, label: m.label, values: { [ids[0]]: m.value?.toFixed(3) } }; finalRows.push(row); }
      row.values[ids[i + 1]] = m.other_value?.toFixed(3);
    });
  });

  const settings = chosen.map(flatSettings);
  const settingKeys = [...new Set(settings.flatMap((s) => Object.keys(s)))].sort();
  const differs = (k) => new Set(settings.map((s) => s[k])).size > 1;
  const settingRows = settingKeys.filter((k) => !onlyDiff || differs(k))
    .map((k) => ({ key: k, label: k, values: Object.fromEntries(chosen.map((r, i) => [r.execution_id, settings[i][k]])) }));
  const same = settingKeys.filter((k) => !differs(k));

  const exportCsv = () => {
    const header = ['', ...columns.map((c) => c.label)];
    const lines = [...finalRows, ...settingRows].map((r) => [r.label, ...columns.map((c) => r.values[c.key])]);
    saveBlob(new Blob([[header, ...lines].map((l) => l.map(csvCell).join(',')).join('\n')], { type: 'text/csv' }), 'run-comparison.csv');
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={(finals.data || []).some(isPreview)} />
        <ToolbarSelect
          ariaLabel="Add run" value="" placeholder="Add run…" minWidth={200} disabled={ids.length >= MAX_RUNS}
          onChange={(id) => setIds([...ids, id])}
          options={all.filter((r) => !ids.includes(r.execution_id)).map((r) => ({ id: r.execution_id, label: `${r.pipeline_name} · ${formatTime(r.started_at)}` }))}
        />
        <Button variant="outlined" size="small" disabled={!chosen.length} onClick={exportCsv}>Export CSV</Button>
      </ToolbarActions>

      <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
        <Typography sx={{ fontSize: 15, fontWeight: 600, mr: 1 }}>Compare runs</Typography>
        {chosen.map((r, i) => (
          <Chip key={r.execution_id} size="small" variant="outlined" label={`${r.pipeline_name} · ${shortId(r.execution_id)}`}
                icon={<Box component="span" sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: `${COLORS[i % COLORS.length]}.main`, ml: '6px !important' }} />}
                onDelete={() => setIds(ids.filter((x) => x !== r.execution_id))} />
        ))}
      </Box>
      {runs.loading && <LinearProgress />}
      {runs.error && <Alert severity="error">{runs.error}</Alert>}
      {!runs.loading && chosen.length < 2 && <Alert severity="info">Add at least two runs to compare them.</Alert>}

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.2fr) minmax(0, 1fr)' }, alignItems: 'start' }}>
        <Panel
          title={metric || 'Metrics'}
          actions={metricNames.length > 1 && (
            <ToolbarSelect ariaLabel="Metric" value={metric} minWidth={150} onChange={setMetric} options={metricNames.map((n) => ({ id: n, label: n }))} />
          )}
        >
          <XYChart
            series={chosen.map((r, i) => ({
              id: r.execution_id, label: `${r.pipeline_name} · ${shortId(r.execution_id)}`, color: COLORS[i % COLORS.length],
              points: seriesOf(metrics.data?.[i], metric).map(([x, y]) => ({ x, y, tip: `${shortId(r.execution_id)} step ${x}: ${y}` })),
            }))}
            legend
            ariaLabel={`${metric} by step for each run`}
          />
        </Panel>
        <Panel title="Final metrics" bodySx={{ px: 0 }}>
          {finals.error && <Alert severity="warning" sx={{ mx: 2 }}>{finals.error}</Alert>}
          {finalRows.length ? (
            <ComparisonTable ariaLabel="Final metrics" labelHeader="Metric" columns={columns} rows={finalRows} />
          ) : <Typography variant="body2" color="text.secondary" sx={{ px: 2 }}>No final metrics to compare.</Typography>}
        </Panel>
      </Box>

      <Panel
        title={onlyDiff ? 'Settings that differ' : 'Settings'}
        actions={<FormControlLabel control={<Checkbox size="small" checked={onlyDiff} onChange={(e) => setOnlyDiff(e.target.checked)} />} label="Only show differences" slotProps={{ typography: { fontSize: 12 } }} />}
        bodySx={{ px: 0 }}
      >
        <ComparisonTable ariaLabel="Step settings" labelHeader="Setting" columns={columns} rows={settingRows} />
        {onlyDiff && chosen.length > 1 && (
          <Typography variant="caption" color="text.secondary" component="div" sx={{ px: 2, pt: 1 }}>
            {same.length ? `Same in all runs: ${same.length} settings.` : 'No setting is the same in all runs.'}
          </Typography>
        )}
      </Panel>
    </Box>
  );
}
