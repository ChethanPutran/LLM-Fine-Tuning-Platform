// Evaluation reports (d21 "Evaluation"): headline tiles with deltas against another version, per-class metrics,
// confusion matrix, slices, the hardest mistakes and the leakage check; export as PDF.
import { useCallback, useState } from 'react';
import {
  Alert, Box, Button, Link, Table, TableBody, TableCell, TableHead, TableRow, ToggleButton, ToggleButtonGroup, Typography,
} from '@mui/material';
import { useNavigate, useParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatTile, ToolbarActions } from '../../components/ui';
import MasterList from '../../components/ui/MasterList';
import PageHeading from '../../components/ui/PageHeading';
import ConfusionMatrix from '../../components/ui/ConfusionMatrix';
import SliceTable from '../../components/ui/SliceTable';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { errorText, PLANNED_ACTION_TEXT } from '../../utils/plannedAction';
import { saveBlob } from '../../utils/download';
import { deltaColor, formatDelta, formatMetric, keyLabel } from '../../utils/metricFormat';
import { getReport, listReports, reportPdf } from './api';
import MistakesDialog from './MistakesDialog';
import SampleThumb from './SampleThumb';

const reportTitle = (s) => (s.model_name ? `${s.model_name}${s.model_version ? ` v${s.model_version}` : ''}` : s.model_uri);
const shortDate = (iso) => new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });

const tileValue = (t) => (t.unit ? `${formatMetric(t.value, t.value >= 10 ? 0 : 1)} ${t.unit}` : formatMetric(t.value));

const PerClass = ({ rows, insights }) => (
  <>
    <Table size="small" aria-label="Per class">
      <TableHead>
        <TableRow>
          <TableCell>Class</TableCell>
          <TableCell align="right">Support</TableCell>
          <TableCell align="right">Precision</TableCell>
          <TableCell align="right">Recall</TableCell>
          <TableCell sx={{ width: '34%' }}>F1</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {rows.map((c) => (
          <TableRow key={c.name}>
            <TableCell>{c.name}</TableCell>
            <TableCell align="right">{c.support.toLocaleString()}</TableCell>
            <TableCell align="right">{c.precision.toFixed(2)}</TableCell>
            <TableCell align="right">{c.recall.toFixed(2)}</TableCell>
            <TableCell>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Box sx={{ flexGrow: 1, height: 8, borderRadius: 4, bgcolor: 'action.hover' }}>
                  <Box sx={{ width: `${Math.round(c.f1 * 100)}%`, height: 8, borderRadius: 4, bgcolor: 'primary.main' }} />
                </Box>
                <Box component="span" sx={{ width: 34, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{c.f1.toFixed(2)}</Box>
              </Box>
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
    {insights.map((line) => <Typography key={line} variant="caption" component="div" sx={{ px: 2, pt: 1 }}>{line}</Typography>)}
  </>
);

function Report({ reportId, listPreview }) {
  const [compare, setCompare] = useState('previous_version');
  const [notice, setNotice] = useState(null);
  const [showMistakes, setShowMistakes] = useState(false);
  const loader = useCallback(() => getReport(reportId, compare || undefined), [reportId, compare]);
  const { data, error } = useApiData(loader);
  const preview = isPreview(data);

  const exportPdf = async () => {
    try {
      saveBlob(await reportPdf(reportId), `evaluation-${reportId}.pdf`);
    } catch (err) {
      setNotice(err?.httpStatus === 501 ? { severity: 'info', text: PLANNED_ACTION_TEXT } : { severity: 'error', text: errorText(err) });
    }
  };
  const share = () => {
    navigator.clipboard?.writeText(window.location.href);
    setNotice({ severity: 'success', text: 'Link to this report copied.' });
  };

  const toolbar = (
    <ToolbarActions>
      <PreviewBadge show={listPreview || preview} />
      <ToggleButtonGroup size="small" exclusive value={compare} onChange={(_, v) => v !== null && setCompare(v)}
                         sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12 } }}>
        <ToggleButton value="">This model</ToggleButton>
        <ToggleButton value="previous_version">
          {data?.baseline?.model_version ? `vs v${data.baseline.model_version}` : 'vs previous'}
        </ToggleButton>
      </ToggleButtonGroup>
      <Button size="small" variant="outlined" onClick={exportPdf}>Export PDF</Button>
      <Button size="small" variant="outlined" onClick={share}>Share…</Button>
    </ToolbarActions>
  );
  if (error) return <>{toolbar}<Alert severity="error">{error}</Alert></>;
  if (!data) return toolbar;
  const s = data.summary;
  const vs = data.baseline?.model_version ? `vs v${data.baseline.model_version}` : 'vs baseline';
  const labels = Object.fromEntries((data.tiles || []).map((t) => [t.key, t.label]));
  const leak = data.leakage_check;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, minWidth: 0 }}>
      {toolbar}
      <PageHeading
        title={`Evaluation report · ${reportTitle(s)}`}
        subtitle={[`${keyLabel(s.split)} split of ${s.dataset_name}`, `${s.samples.toLocaleString()} samples`,
          s.run_number ? `run #${s.run_number}` : null, shortDate(s.created_at)].filter(Boolean).join(' · ')}
      />
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(170px, 1fr))' }}>
        {Object.entries(s.headline || {}).filter(([k]) => !labels[k]).map(([k, v]) => (
          <StatTile key={k} label={keyLabel(k)} value={formatMetric(v)}
                    hint={compare && typeof data.baseline?.headline?.[k] === 'number' ? `${formatDelta(v - data.baseline.headline[k])} ${vs}` : null} />
        ))}
        {data.tiles.map((t) => (
          <StatTile
            key={t.key}
            label={t.context ? `${t.label}, ${t.context}` : t.label}
            value={tileValue(t)}
            hint={t.delta !== null && t.delta !== undefined && compare ? (
              <Box component="span" sx={{ color: deltaColor(t.delta, t.higher_is_better) }}>
                {`${formatDelta(t.delta, t.unit ? 0 : 3)}${t.unit ? ` ${t.unit}` : ''} ${vs}`}
              </Box>
            ) : null}
          />
        ))}
      </Box>

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.15fr) minmax(0, 1fr)' } }}>
        <Panel title="Per class" bodySx={{ px: 0, pb: 1.5 }}>
          {data.per_class.length
            ? <PerClass rows={data.per_class} insights={data.insights} />
            : <Typography variant="body2" color="text.secondary" sx={{ px: 2 }}>Per-class metrics apply to classifiers only.</Typography>}
        </Panel>
        <Panel title="Confusion matrix">
          {data.confusion_matrix
            ? <ConfusionMatrix {...data.confusion_matrix} />
            : <Typography variant="body2" color="text.secondary">No confusion matrix for this task.</Typography>}
        </Panel>
      </Box>

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1fr) minmax(0, 1fr)' } }}>
        <Panel title="Slices" bodySx={{ px: 0, pb: 1 }}>
          <SliceTable slices={data.slices} labels={labels} metrics={Object.keys(data.slices[0]?.metrics || {}).slice(0, 1)} />
        </Panel>
        <Panel
          title="Hardest mistakes"
          actions={data.mistakes_total > 0 && (
            <Link component="button" variant="body2" onClick={() => setShowMistakes(true)}>All {data.mistakes_total}</Link>
          )}
        >
          <Box sx={{ display: 'flex', gap: 1.25, flexWrap: 'wrap', mb: 1.5 }}>
            {data.mistakes_preview.map((m) => (
              <Box key={m.sample_id} sx={{ display: 'flex', flexDirection: 'column', gap: 0.375, width: 120 }}>
                <SampleThumb url={m.image_url} alt={m.file || m.sample_id} size={120} />
                <Typography sx={{ fontSize: 11 }} noWrap title={`${m.true_class} → ${m.predicted_class}`}>
                  {m.true_class} → {m.predicted_class}
                </Typography>
                <Typography variant="caption">p = {m.confidence.toFixed(2)}</Typography>
              </Box>
            ))}
          </Box>
          {leak && (
            <Alert severity={leak.status === 'passed' ? 'info' : leak.status === 'failed' ? 'warning' : 'info'} icon={false}>
              {leak.status === 'passed' && `Leakage check passed: no test sample is a near-duplicate of a training sample (${leak.method}).`}
              {leak.status === 'failed' && `Leakage check failed: ${leak.duplicates} test samples are near-duplicates of training samples (${leak.method}).`}
              {leak.status === 'not_run' && 'Leakage check not run for this report.'}
            </Alert>
          )}
        </Panel>
      </Box>
      <MistakesDialog reportId={reportId} total={data.mistakes_total} open={showMistakes} onClose={() => setShowMistakes(false)} />
    </Box>
  );
}

export default function Evaluation() {
  const navigate = useNavigate();
  const { reportId } = useParams();
  const list = useApiData(listReports);
  const reports = list.data?.items || [];
  const selected = reportId || reports[0]?.report_id || null;

  return (
    <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '250px minmax(0, 1fr)' }, maxWidth: 1400 }}>
      {!selected && <ToolbarActions><PreviewBadge show={isPreview(list.data)} /></ToolbarActions>}
      <MasterList
        title="Reports"
        loading={list.loading}
        items={reports.map((r) => ({
          id: r.report_id,
          primary: reportTitle(r),
          secondary: `${keyLabel(r.split)} · ${r.dataset_name} · ${shortDate(r.created_at)}`,
        }))}
        selectedId={selected}
        onSelect={(id) => navigate(`/evaluation/${encodeURIComponent(id)}`)}
        empty="No evaluation reports yet. Add an Evaluate step to a pipeline to create one."
      />
      {list.error && <Alert severity="error">{list.error}</Alert>}
      {selected && <Report key={selected} reportId={selected} listPreview={isPreview(list.data)} />}
    </Box>
  );
}
