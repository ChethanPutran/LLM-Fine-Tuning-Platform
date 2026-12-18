// Deployments (d21 "Deployments"): the project's model servers with status and target; one deployment's endpoint,
// health, 24 h traffic, latency and replicas, a test request, a code snippet; restart, remove, monitor, roll out.
import { useCallback, useState } from 'react';
import { Alert, Box, Button, IconButton, Link, Tab, Tabs, Tooltip, Typography } from '@mui/material';
import { ContentCopy } from '@mui/icons-material';
import { Link as RouterLink, useNavigate, useParams } from 'react-router-dom';
import { Panel, PreviewBadge, StatTile, StatusDot, ToolbarActions } from '../../components/ui';
import MasterList from '../../components/ui/MasterList';
import PageHeading from '../../components/ui/PageHeading';
import CodeBlock from '../../components/ui/CodeBlock';
import { stateTone } from '../../components/ui/stateTone';
import { statusLabel } from '../../components/ui/status';
import { MONO_STACK } from '../../components/Theme';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { runAction, errorText } from '../../utils/plannedAction';
import { formatPercent, sinceText } from '../../utils/metricFormat';
import { getDeployment, getStageCatalog, listDeployments, removeDeployment, restartDeployment } from './api';
import { deploymentLine, deploymentTitle, replicaLine } from './format';
import TryIt from './TryIt';

// "Coming soon" targets come from the deployment stage's catalog options (disabled = planned), never from here.
const comingSoon = (catalog) => {
  const stages = catalog?.stages || catalog || [];
  const stage = Array.isArray(stages) ? stages.find((s) => s.id === 'deployment') : null;
  const field = [...(stage?.fields || []), ...(stage?.advancedFields || [])].find((f) => f.key === 'deployment_target');
  return (field?.options || []).filter((o) => o.disabled).map((o) => o.label);
};

const Usage = ({ usage }) => {
  const langs = Object.keys(usage || {});
  const [lang, setLang] = useState(langs[0]);
  if (!langs.length) return null;
  const current = usage[lang] !== undefined ? lang : langs[0];
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
      {langs.length > 1 && (
        <Tabs value={current} onChange={(_, v) => setLang(v)} sx={{ minHeight: 32, '& .MuiTab-root': { minHeight: 32, py: 0 } }}>
          {langs.map((l) => <Tab key={l} value={l} label={l} />)}
        </Tabs>
      )}
      <CodeBlock title="Call it from code" aside={current} code={usage[current]} />
    </Box>
  );
};

function DeploymentDetail({ deploymentId, listPreview, onChanged }) {
  const navigate = useNavigate();
  const [notice, setNotice] = useState(null);
  const loader = useCallback(() => getDeployment(deploymentId), [deploymentId]);
  const { data, error } = useApiData(loader);
  const preview = isPreview(data);

  const restart = async () => {
    setNotice(await runAction(() => restartDeployment(deploymentId), 'Restarting all replicas.'));
  };
  const remove = async () => {
    if (!window.confirm('Remove this deployment? Its containers are stopped and deleted.')) return;
    try {
      const result = await removeDeployment(deploymentId);
      setNotice({ severity: 'success', text: `Removed ${result.removed_containers?.length ?? 0} containers.` });
      onChanged();
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
    }
  };

  const base = `/deployments/${encodeURIComponent(deploymentId)}`;
  const toolbar = (
    <ToolbarActions>
      <PreviewBadge show={listPreview || preview} />
      <Button size="small" variant="outlined" onClick={() => navigate(`${base}/monitoring`)}>Monitoring</Button>
      <Button size="small" variant="outlined" onClick={() => navigate(`${base}/rollouts`)}>
        {data?.summary?.active_rollout_id ? 'Rollout' : 'Roll out…'}
      </Button>
      <Button size="small" variant="outlined" onClick={restart}>Restart</Button>
      <Button size="small" variant="outlined" color="error" onClick={remove}>Remove</Button>
    </ToolbarActions>
  );
  if (error) return <>{toolbar}<Alert severity="error">{error}</Alert></>;
  if (!data) return toolbar;
  const s = data.summary;
  const t = data.traffic_24h;
  const route = (data.routes[0] || '').split(' ').pop();
  const url = s.endpoint ? `${s.endpoint}${route}` : null;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, minWidth: 0 }}>
      {toolbar}
      <PageHeading title={deploymentTitle(s)} subtitle={deploymentLine(s, data.target_label)}>
        <StatusDot tone={stateTone(s.status)} label={statusLabel(s.status)} />
      </PageHeading>
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      <Panel bodySx={{ py: 1.25 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, flexWrap: 'wrap' }}>
          <Typography variant="caption">Endpoint</Typography>
          <Typography sx={{ fontFamily: MONO_STACK, fontSize: 12 }}>{url || 'not running'}</Typography>
          {url && (
            <Tooltip title="Copy">
              <IconButton size="small" aria-label="Copy endpoint" onClick={() => navigator.clipboard?.writeText(url)}>
                <ContentCopy sx={{ fontSize: 14 }} />
              </IconButton>
            </Tooltip>
          )}
          <Box sx={{ flexGrow: 1 }} />
          <Typography variant="caption">
            {data.api_key_required
              ? <>API key required · <Link component={RouterLink} to="/access">rotate in Access</Link></>
              : 'No API key required'}
          </Typography>
        </Box>
      </Panel>

      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: 'repeat(auto-fill, minmax(180px, 1fr))' }}>
        <StatTile label="Health" value={<StatusDot tone={stateTone(data.health.status)} label={statusLabel(data.health.status)} sx={{ fontSize: 16, fontWeight: 700 }} />}
                  hint={`${data.health.path} ${sinceText(data.health.checked_at)} ago${data.health.response_ms ? ` · ${data.health.response_ms} ms` : ''}`} />
        <StatTile label={`Requests, ${t.window}`} value={t.requests.toLocaleString()} hint={`${formatPercent(t.error_rate)} errors`} />
        <StatTile label="Latency p50 / p95" value={`${t.latency_p50_ms ?? '—'} / ${t.latency_p95_ms ?? '—'} ms`} hint={data.runtime_label} />
        <StatTile label="Replicas" value={`${s.replicas_ready} / ${s.replicas_desired}`} hint="containers ready" />
      </Box>

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1fr) minmax(0, 1fr)' } }}>
        <TryIt deploymentId={deploymentId} routes={data.routes} inputKind={data.input_kind} />
        <Usage usage={data.usage} />
      </Box>
    </Box>
  );
}

export default function Deployments() {
  const navigate = useNavigate();
  const { deploymentId } = useParams();
  const list = useApiData(listDeployments);
  const catalog = useApiData(getStageCatalog);
  const deployments = list.data || [];
  const selected = deploymentId || deployments[0]?.deployment_id || null;
  const soon = comingSoon(catalog.data);

  return (
    <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '250px minmax(0, 1fr)' }, maxWidth: 1400 }}>
      {!selected && <ToolbarActions><PreviewBadge show={isPreview(list.data)} /></ToolbarActions>}
      <MasterList
        title="Deployments"
        loading={list.loading}
        items={deployments.map((d) => ({
          id: d.deployment_id,
          primary: deploymentTitle(d),
          secondary: <><StatusDot tone={stateTone(d.status)} label={statusLabel(d.status)} size="small" /> · {replicaLine(d)}</>,
        }))}
        selectedId={selected}
        onSelect={(id) => navigate(`/deployments/${encodeURIComponent(id)}`)}
        empty="No deployments yet. Deploy a model version from Models."
        footer={soon.length ? `Coming soon: ${soon.join(', ')}.` : null}
      />
      {list.error && <Alert severity="error">{list.error}</Alert>}
      {selected && <DeploymentDetail key={selected} deploymentId={selected} listPreview={isPreview(list.data)} onChanged={list.reload} />}
    </Box>
  );
}
