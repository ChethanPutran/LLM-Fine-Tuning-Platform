// First-run page (redesign screen "Onboarding"): what hardware was found, the getting-started checklist and sample
// projects that come with data and a ready pipeline. Checklist and samples come from the API.
import { useEffect, useState } from 'react';
import { Alert, Box, Button, LinearProgress, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, StatusDot, ToolbarActions } from '../../components/ui';
import MediaCard from '../../components/ui/MediaCard.jsx';
import StepNumber from '../../components/ui/StepNumber.jsx';
import { isPreview } from '../../services/contractPreview.js';
import { openProject } from '../../services/project.js';
import { pagePath } from '../../navigation/objectRoutes';
import { errorText, outcomeNotice, runAction } from '../../utils/plannedActions';
import { getChecklist, getSystemMetrics, instantiateSample, listSamples } from './api';

// Sample card tints per modality key (presentation only).
const TINTS = { vision: '#5E9BF0', tabular: '#6FBF8E', text: '#B08AD9', audio: '#F0A85E', time_series: '#7FB7C9' };

const gpuText = (gpu) => {
  if (!gpu) return null;
  if (!gpu.count) return 'No GPU found: training runs on the CPU';
  const d = gpu.devices?.[0];
  const mem = d?.memory_total_gb ? ` ${Math.round(d.memory_total_gb)} GB` : '';
  return `${gpu.count} GPU${gpu.count > 1 ? 's' : ''} found${d?.name ? `: ${d.name}${mem}` : ''}`;
};

export default function Onboarding() {
  const navigate = useNavigate();
  const [checklist, setChecklist] = useState(null);
  const [samples, setSamples] = useState(null);
  const [gpu, setGpu] = useState(null);
  const [flags, setFlags] = useState({});
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    let cancelled = false;
    getChecklist().then((c) => { if (!cancelled) { setChecklist(c); setFlags((f) => ({ ...f, checklist: isPreview(c) })); } })
      .catch((e) => !cancelled && setNotice({ severity: 'error', text: errorText(e) }));
    listSamples().then((s) => { if (!cancelled) { setSamples(Array.isArray(s) ? s : []); setFlags((f) => ({ ...f, samples: isPreview(s) })); } })
      .catch((e) => { if (!cancelled) { setSamples([]); setNotice({ severity: 'error', text: errorText(e) }); } });
    getSystemMetrics().then((m) => { if (!cancelled) setGpu(m?.gpu || null); }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const trySample = async (sample) => {
    setBusy(sample.id);
    const outcome = await runAction(() => instantiateSample(sample.id));
    setBusy(null);
    if (outcome.data) openProject(outcome.data.project.id);
    else setNotice(outcomeNotice(outcome));
  };

  const hardware = gpuText(gpu);
  const progress = checklist?.total ? (100 * checklist.done) / checklist.total : 0;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 3, maxWidth: 980, px: { md: 3 }, py: { md: 1.5 } }}>
      <ToolbarActions><PreviewBadge show={Object.values(flags).some(Boolean)} /></ToolbarActions>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
        <Typography sx={{ fontSize: 30, fontWeight: 700 }}>Welcome to Modelwright</Typography>
        <Typography color="text.secondary" sx={{ fontSize: 14, maxWidth: 620, lineHeight: 1.5 }}>
          Build, train and deploy models for images, tables, text and more. These steps get you from data to a working model.
        </Typography>
        {hardware && <StatusDot status={gpu?.count ? 'healthy' : 'pending'} label={hardware} sx={{ color: 'text.secondary', pt: 0.5 }} />}
      </Box>

      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      <Panel title="Get started" actions={checklist && <Typography variant="caption">{checklist.done} of {checklist.total} done</Typography>}>
        {!checklist ? <LinearProgress /> : (
          <>
            <LinearProgress variant="determinate" value={Math.max(progress, 2)} sx={{ height: 6, borderRadius: 3, mb: 0.5 }} aria-label="Checklist progress" />
            {checklist.steps.map((s, i) => {
              const target = pagePath(s.target);
              const first = checklist.steps.findIndex((x) => !x.done) === i;
              return (
                <Box key={s.id} sx={{ display: 'flex', alignItems: 'center', gap: 1.5, py: 1.25, borderTop: 1, borderColor: 'divider' }}>
                  <StepNumber n={s.number} state={s.done ? 'done' : first ? 'current' : 'todo'} size={26} />
                  <Box sx={{ flexGrow: 1 }}>
                    <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{s.title}</Typography>
                    <Typography variant="caption">{s.description}</Typography>
                  </Box>
                  <Button variant={first ? 'contained' : 'outlined'} disabled={!target} onClick={() => navigate(target)}>{s.cta_label}</Button>
                </Box>
              );
            })}
          </>
        )}
      </Panel>

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
        <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1.25 }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600 }}>Try a sample project</Typography>
          <Typography variant="caption">Comes with data and a ready pipeline. Nothing to set up.</Typography>
        </Box>
        {!samples && <LinearProgress />}
        <Box sx={{ display: 'grid', gap: 1.75, gridTemplateColumns: { xs: '1fr', md: 'repeat(3, minmax(0, 1fr))' } }}>
          {(samples || []).map((s) => (
            <MediaCard
              key={s.id}
              tint={TINTS[s.modality] || '#8E8E93'}
              tag={s.modality_label}
              title={s.title}
              description={s.available ? s.description : s.unavailable_reason || s.description}
              meta={`${s.data_summary} · ${s.estimate}`}
              disabled={!s.available || busy !== null}
              onClick={() => trySample(s)}
            />
          ))}
        </Box>
      </Box>
    </Box>
  );
}
