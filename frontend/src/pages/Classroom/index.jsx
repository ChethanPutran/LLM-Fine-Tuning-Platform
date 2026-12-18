// Classroom (d21 "Classroom"): instructor view of a course project. Tabs: each assignment, the roster, and the bundles
// published to the course.
import { useCallback, useState } from 'react';
import { Alert, Box, Button, LinearProgress, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { PageHeading, PreviewBadge, designPageSx } from '../../components/ui';
import SegmentedControl from '../../components/ui/SegmentedControl';
import { apiService } from '../../services/api';
import { isPreview } from '../../services/contractPreview';
import { useApiData } from '../../hooks/useApiData';
import { PLANNED_ACTION_TEXT, errorText, runAction } from '../../utils/plannedAction';
import { bundleDownloadPath, getClassroom, publishBundle } from './api';
import AssignmentView from './AssignmentView';
import BundlesView from './BundlesView';
import PublishDialog from './PublishDialog';
import RosterView from './RosterView';

export default function Classroom() {
  const navigate = useNavigate();
  const { data: course, error, loading } = useApiData(getClassroom);
  const [tab, setTab] = useState(null);
  const [message, setMessage] = useState(null);
  const [publishing, setPublishing] = useState(false);
  const [assignmentPreview, setAssignmentPreview] = useState(false);
  const onAssignmentData = useCallback((d) => setAssignmentPreview(Object.values(d).some(isPreview)), []);

  const download = async (bundle) => {
    try {
      const blob = await apiService.request(bundleDownloadPath(bundle.export_id), { responseType: 'blob' });
      if (isPreview(blob)) { setMessage({ severity: 'info', text: PLANNED_ACTION_TEXT }); return; }
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = bundle.file_name;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setMessage({ severity: 'error', text: errorText(err) });
    }
  };

  if (loading) return <LinearProgress />;
  if (error) return <Alert severity="info">This project is not a course: {error}</Alert>;

  const tabs = [...course.assignments.map((a) => ({ id: a.id, label: a.title })), { id: 'students', label: 'Students' }, { id: 'bundles', label: 'Bundles' }];
  const current = tab || tabs[0].id;
  const assignment = course.assignments.find((a) => a.id === current);
  const instructor = course.viewer_role === 'instructor';

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: '14px', minWidth: 0, ...designPageSx(16, 20) }}>
      <PageHeading
        title={`${course.code} · ${course.title}`}
        subtitle={`Classroom · ${course.student_count} students · ${course.viewer_role} view`}
        beside={<SegmentedControl variant="pill" ariaLabel="Course view" options={tabs} value={current} onChange={setTab} />}
      >
        <PreviewBadge show={isPreview(course) || assignmentPreview} />
        {instructor && <Button variant="outlined" onClick={() => setPublishing(true)}>Publish Bundle…</Button>}
        <Button variant="contained" onClick={() => navigate('/dashboard?tab=runs')}>Compare All Runs</Button>
      </PageHeading>

      {message && <Alert severity={message.severity} onClose={() => setMessage(null)}>{message.text}</Alert>}

      {assignment && <AssignmentView assignmentId={assignment.id} onDownload={download} onData={onAssignmentData} />}
      {current === 'students' && <RosterView />}
      {current === 'bundles' && <BundlesView onDownload={download} />}

      <PublishDialog
        open={publishing} onClose={() => setPublishing(false)}
        onPublish={async (body) => { setPublishing(false); setMessage(await runAction(() => publishBundle(body), `${body.title} published.`)); }}
      />
    </Box>
  );
}
