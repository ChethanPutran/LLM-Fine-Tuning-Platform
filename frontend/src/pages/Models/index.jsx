// Model registry (d21 "Models"): registered models, a model's versions with stage and headline metrics, and the
// selected version's confusion matrix, lineage and reproducibility record; promote, download, deploy, export.
import { useCallback, useState } from 'react';
import { Alert, Box, Button, Divider, IconButton, Menu, MenuItem, Typography } from '@mui/material';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { MoreHoriz } from '@mui/icons-material';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import MasterList from '../../components/ui/MasterList';
import PageHeading from '../../components/ui/PageHeading';
import ConfusionMatrix from '../../components/ui/ConfusionMatrix';
import KeyValueList from '../../components/ui/KeyValueList';
import { useApiData } from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { runAction, errorText } from '../../utils/plannedAction';
import { saveBlob } from '../../utils/download';
import { keyLabel } from '../../utils/metricFormat';
import { deployModel, downloadArtifact, getModel, getModelVersion, listModels, updateModelVersion } from './api';
import VersionTable from './VersionTable';
import LineageChain from './LineageChain';

const STAGE_ACTIONS = [
  { stage: 'production', label: 'Promote to production' },
  { stage: 'staging', label: 'Move to staging' },
  { stage: 'archived', label: 'Archive' },
];

const modelLine = (m) => {
  const versions = `${m.version_count} ${m.version_count === 1 ? 'version' : 'versions'}`;
  if (m.production_version) return `${versions} · v${m.production_version} in production`;
  if (m.staging_version) return `${versions} · staging`;
  return `${versions} · ${(m.task_label || keyLabel(m.task)).toLowerCase()}`;
};

const Reproducibility = ({ record }) => (record ? (
  <KeyValueList sx={{ mt: 2 }} labelWidth={200} rows={[
    ['Code version', record.code_version && `commit ${record.code_version}`],
    ['Environment', record.environment],
    ['Data hash', record.data_hash],
    ['Seed', record.seed],
  ]} />
) : null);

function ModelDetail({ name, listPreview }) {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [menu, setMenu] = useState(null);
  const [more, setMore] = useState(null);
  const [notice, setNotice] = useState(null);
  const modelLoader = useCallback(() => getModel(name), [name]);
  const model = useApiData(modelLoader);
  const versions = model.data?.versions || [];
  const chosen = Number(params.get('version'));
  const selected = versions.find((v) => v.version === chosen)
    || versions.find((v) => v.stage === 'production') || versions[0] || null;
  const selectedVersion = selected?.version;
  const versionLoader = useCallback(
    () => (selectedVersion ? getModelVersion(name, selectedVersion) : Promise.resolve(null)),
    [name, selectedVersion],
  );
  const detail = useApiData(versionLoader);
  const version = detail.data?.summary ? { ...selected, ...detail.data.summary } : selected;
  const uri = version?.model_uri || version?.uri || null;

  const setStage = async (stage) => {
    setMenu(null);
    setNotice(await runAction(() => updateModelVersion(name, version.version, { stage }), `v${version.version} is now ${stage}.`));
    model.reload();
  };

  const download = async () => {
    try {
      const blob = await downloadArtifact(uri);
      saveBlob(blob, blob.type === 'application/zip' ? `${name}-v${version.version}.zip` : uri.split('/').pop());
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
    }
  };

  const deploy = async () => {
    if (!window.confirm(`Deploy ${name} v${version.version} as a Docker model server?`)) return;
    try {
      const job = await deployModel(uri);
      setNotice({ severity: 'success', text: `Deployment started (job ${job.job_id}).` });
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
    }
  };

  if (model.error) return <Alert severity="error">{model.error}</Alert>;
  if (!model.data) return null;
  const m = model.data;
  const facts = [
    m.task_label || keyLabel(m.task),
    m.classes?.length ? `${m.classes.length} classes` : null,
    m.graph_name ? `graph ${m.graph_name}` : null,
  ].filter(Boolean).join(' · ');
  const versionPath = version ? `/models/${encodeURIComponent(name)}/versions/${version.version}` : '';

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, minWidth: 0 }}>
      <ToolbarActions>
        <PreviewBadge show={listPreview || isPreview(model.data) || isPreview(detail.data)} />
        <Button size="small" variant="outlined" disabled={!uri} onClick={download}>Download</Button>
        <Button size="small" variant="outlined" disabled={!version} onClick={(e) => setMenu(e.currentTarget)}>
          {version ? `Promote v${version.version}…` : 'Promote…'}
        </Button>
        <Button size="small" variant="contained" disabled={!uri} onClick={deploy}>Deploy…</Button>
        <IconButton size="small" aria-label="More actions" disabled={!version} onClick={(e) => setMore(e.currentTarget)}>
          <MoreHoriz fontSize="small" />
        </IconButton>
      </ToolbarActions>
      <Menu anchorEl={more} open={Boolean(more)} onClose={() => setMore(null)}>
        <MenuItem onClick={() => navigate(`${versionPath}/export`)}>Export…</MenuItem>
        <MenuItem onClick={() => navigate(`${versionPath}/card`)}>Model card</MenuItem>
        {detail.data?.evaluation_report_id && <Divider />}
        {detail.data?.evaluation_report_id && (
          <MenuItem onClick={() => navigate(`/evaluation/${detail.data.evaluation_report_id}`)}>Evaluation report</MenuItem>
        )}
      </Menu>
      <Menu anchorEl={menu} open={Boolean(menu)} onClose={() => setMenu(null)}>
        {STAGE_ACTIONS.map((a) => (
          <MenuItem key={a.stage} disabled={version?.stage === a.stage} onClick={() => setStage(a.stage)}>{a.label}</MenuItem>
        ))}
      </Menu>

      <PageHeading title={m.name} subtitle={facts} />
      {m.description && <Typography variant="body2" color="text.secondary">{m.description}</Typography>}
      {notice && <Alert severity={notice.severity} onClose={() => setNotice(null)}>{notice.text}</Alert>}

      <VersionTable
        versions={versions}
        metricLabels={m.metric_labels}
        selected={version?.version}
        onSelect={(v) => setParams((p) => { const next = new URLSearchParams(p); next.set('version', v); return next; })}
      />

      {version && (
        <Box sx={{ display: 'grid', gap: '14px', gridTemplateColumns: { xs: '1fr', lg: 'minmax(0, 1fr) minmax(0, 1fr)' } }}>
          <Panel title={`v${version.version} · confusion matrix${detail.data?.evaluation_split
            ? ` (${detail.data.evaluation_split}${detail.data.evaluation_samples
              ? `, ${detail.data.evaluation_samples.toLocaleString()} ${detail.data.evaluation_unit || 'samples'}` : ''})` : ''}`}>
            {detail.data?.confusion_matrix
              ? <ConfusionMatrix {...detail.data.confusion_matrix} showToggle={false} />
              : <Typography variant="body2" color="text.secondary">No evaluation of this version yet.</Typography>}
          </Panel>
          <Panel title={`v${version.version} · lineage`}>
            <LineageChain uri={uri} label={`model v${version.version}`} steps={detail.data?.lineage} />
            <Reproducibility record={detail.data?.reproducibility} />
          </Panel>
        </Box>
      )}
    </Box>
  );
}

export default function Models() {
  const navigate = useNavigate();
  const { modelName } = useParams();
  const list = useApiData(listModels);
  const models = list.data || [];
  const selected = modelName || models[0]?.name || null;

  return (
    <Box sx={{ minWidth: 0 }}>
      {!selected && <ToolbarActions><PreviewBadge show={isPreview(list.data)} /></ToolbarActions>}
      <MasterList
        title="Models"
        loading={list.loading}
        items={models.map((m) => ({ id: m.name, primary: m.name, secondary: modelLine(m) }))}
        selectedId={selected}
        onSelect={(id) => navigate(`/models/${encodeURIComponent(id)}`)}
        empty="No registered models yet."
      />
      {list.error && <Alert severity="error">{list.error}</Alert>}
      {selected && <ModelDetail key={selected} name={selected} listPreview={isPreview(list.data)} />}
    </Box>
  );
}
