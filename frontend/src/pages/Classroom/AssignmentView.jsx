// One assignment: the brief, due date, starter bundle and quota; status counts; students; and the final metric of
// every submitted run against the starter's baseline.
import { useCallback } from 'react';
import { Alert, Box, LinearProgress, Link, Typography } from '@mui/material';
import { Panel, StatTile } from '../../components/ui';
import HorizontalBars from '../../components/ui/HorizontalBars';
import { useApiData } from '../../hooks/useApiData';
import { formatTime } from '../../utils/format';
import { loadAssignment } from './api';
import StudentsTable from './StudentsTable';

const Fact = ({ label, children }) => (
  <>
    <Typography variant="caption" color="text.secondary">{label}</Typography>
    <Typography sx={{ fontSize: 12 }}>{children}</Typography>
  </>
);

export default function AssignmentView({ assignmentId, onDownload, onData }) {
  const load = useCallback(() => loadAssignment(assignmentId).then((d) => { onData(d); return d; }), [assignmentId, onData]);
  const { data, error, loading } = useApiData(load);
  if (loading) return <LinearProgress />;
  if (error) return <Alert severity="error">Could not load the assignment: {error}</Alert>;

  const { assignment: a, students, results } = data;
  const st = a.stats;
  const values = results.map((r) => r.value);
  const all = a.baseline_value === null || a.baseline_value === undefined ? values : [...values, a.baseline_value];
  const lo = Math.min(...all);
  const hi = Math.max(...all);
  const pad = (hi - lo) * 0.25 || Math.abs(hi) * 0.1 || 1;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      <Panel bodySx={{ pt: 1.5, display: 'flex', gap: 2, flexWrap: 'wrap', alignItems: 'center' }}>
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.4, flex: '1 1 360px' }}>
          <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>{a.title}</Typography>
          <Typography sx={{ fontSize: 15, fontWeight: 600 }}>{a.brief}</Typography>
          <Typography variant="caption" color="text.secondary">{a.starting_point}</Typography>
        </Box>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'auto auto', gap: '3px 12px', alignItems: 'baseline' }}>
          <Fact label="Due">{formatTime(a.due_at)}</Fact>
          <Fact label="Starter bundle">
            {a.starter_bundle ? <Link component="button" onClick={() => onDownload(a.starter_bundle)}>{a.starter_bundle.file_name}</Link> : '—'}
          </Fact>
          <Fact label="GPU quota">{a.gpu_quota_hours} h per student</Fact>
        </Box>
      </Panel>

      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))' }}>
        <StatTile label="Submitted" value={`${st.submitted} / ${st.total}`} hint={st.total ? `${Math.round((100 * st.submitted) / st.total)}%` : ''} />
        <StatTile label="In progress" value={st.in_progress} hint="working" />
        <StatTile label="Not started" value={st.not_started} hint={st.reminders_sent ? `${st.reminders_sent} reminders sent` : 'no reminders sent'} />
        <StatTile
          label={`Best ${a.metric.label.toLowerCase()}`} value={st.best_value ?? '—'}
          hint={a.baseline_value !== null && a.baseline_value !== undefined ? `baseline bundle ${a.baseline_value}` : ''}
        />
      </Box>

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1.5fr) minmax(0, 1fr)' } }}>
        <Panel title="Students" bodySx={{ px: 0, pb: 1 }}>
          <StudentsTable students={students.items} metricLabel={a.metric.label} />
          <Typography variant="caption" color="text.secondary" component="div" sx={{ px: 2, pt: 1 }}>
            Showing {students.items.length} of {students.total} · sorted by status
          </Typography>
        </Panel>
        <Panel
          title={`Final ${a.metric.label.toLowerCase()}, submitted runs`}
          actions={<Typography variant="caption" color="text.secondary">{a.metric.direction === 'min' ? 'lower is better' : 'higher is better'}</Typography>}
        >
          {results.length === 0 ? (
            <Typography variant="body2" color="text.secondary">No submitted runs yet.</Typography>
          ) : (
            <HorizontalBars
              ariaLabel={`Final ${a.metric.label} of submitted runs`}
              min={Math.max(0, lo - pad)} max={hi + pad * 0.2}
              baseline={a.baseline_value !== null && a.baseline_value !== undefined ? { value: a.baseline_value, label: `baseline ${a.baseline_value}` } : null}
              items={results.map((r) => ({ key: r.execution_id, label: r.name, value: r.value, display: r.value.toFixed(2), tip: `${r.name}: ${r.value}` }))}
            />
          )}
        </Panel>
      </Box>
    </Box>
  );
}
