// Dataset explorer (d21 "DatasetExplorer", /datasets/:datasetId): samples, statistics, quality checks and versions of
// one dataset version. Opened from the Datasets list.
import { useCallback, useMemo, useState } from 'react';
import { Alert, Box, Button, LinearProgress } from '@mui/material';
import { PlayArrow } from '@mui/icons-material';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { PreviewBadge, ToolbarActions } from '../../../components/ui';
import ScreenHeader from '../../../components/ui/ScreenHeader';
import SegmentedControl from '../../../components/ui/SegmentedControl';
import ToolbarSelect from '../../../components/ui/ToolbarSelect';
import useApiData from '../../../hooks/useApiData';
import { isPreview } from '../../../services/contractPreview';
import { setBuilderPrefill } from '../../../utils/builderPrefill';
import { getDataset, getQuality, getStatistics, getVersionDiff, getVersions, listDatasets } from '../api';
import { builderTarget } from '../builderTarget';
import QualityTab from './QualityTab';
import SamplesTab from './SamplesTab';
import StatisticsTab from './StatisticsTab';
import VersionsTab from './VersionsTab';

const TABS = [
  { value: 'samples', label: 'Samples' },
  { value: 'statistics', label: 'Statistics' },
  { value: 'quality', label: 'Quality' },
  { value: 'versions', label: 'Versions' },
];
const UNIT = { image: 'images', text: 'records', table: 'rows' };
const day = (iso) => new Date(iso).toLocaleDateString([], { day: 'numeric', month: 'short' });

export default function DatasetExplorer() {
  const { datasetId } = useParams();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const tab = TABS.some((t) => t.value === params.get('tab')) ? params.get('tab') : 'statistics';
  const [picked, setPicked] = useState(null);

  const list = useApiData(listDatasets);
  const loadSummary = useCallback(() => getDataset(datasetId), [datasetId]);
  const summary = useApiData(loadSummary);
  const loadVersions = useCallback(() => getVersions(datasetId), [datasetId]);
  const versions = useApiData(loadVersions);

  const versionList = useMemo(() => versions.data || [], [versions.data]);
  const version = picked || summary.data?.current_version || versionList.find((v) => v.is_current)?.version || versionList[0]?.version;
  const selectedVersion = versionList.find((v) => v.version === version);

  const loadStats = useCallback(() => (version ? getStatistics(datasetId, version) : Promise.resolve(null)), [datasetId, version]);
  const stats = useApiData(loadStats);
  const loadQuality = useCallback(() => (version ? getQuality(datasetId, version) : Promise.resolve(null)), [datasetId, version]);
  const quality = useApiData(loadQuality);
  const parent = selectedVersion?.parent_version;
  const loadDiff = useCallback(
    () => (version && parent ? getVersionDiff(datasetId, version, parent) : Promise.resolve(null)),
    [datasetId, version, parent],
  );
  const diff = useApiData(loadDiff);

  // The uploaded dataset as the list knows it; the planned summary adds counts and the current version.
  const listed = (list.data || []).find((d) => d.id === datasetId);
  const dataset = { ...(summary.data || {}), ...(listed || {}) };
  const unit = UNIT[summary.data?.modality] || 'items';
  const preview = [summary, versions, stats, quality, diff].some((r) => isPreview(r.data));
  const producer = summary.data?.produced_by;
  const subtitle = [
    summary.data?.item_count != null ? `${summary.data.item_count.toLocaleString()} ${unit}` : null,
    summary.data?.class_count != null ? `${summary.data.class_count} classes` : null,
    producer ? `built by ${producer.pipeline_name}` : 'uploaded',
  ].filter(Boolean).join(' · ');

  const useInPipeline = () => {
    const target = builderTarget(dataset);
    setBuilderPrefill(target.stage, target.config);
    navigate('/dashboard?tab=builder');
  };
  const setTab = (value) => {
    const next = new URLSearchParams(params);
    next.set('tab', value);
    setParams(next, { replace: true });
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        <ToolbarSelect
          ariaLabel="Version" value={version} onChange={setPicked} minWidth={150}
          options={versionList.map((v) => ({ value: v.version, label: `${v.version} · ${day(v.created_at)}${v.is_current ? ' (current)' : ''}` }))}
        />
        <SegmentedControl ariaLabel="View" value={tab} onChange={setTab} options={TABS} />
        <Button variant="contained" size="small" startIcon={<PlayArrow />} disabled={!dataset.path} onClick={useInPipeline}>
          Use in Pipeline
        </Button>
      </ToolbarActions>

      <ScreenHeader back={{ to: '/datasets', label: 'Datasets' }} title={dataset.name || datasetId} subtitle={subtitle} />
      {(summary.loading || stats.loading) && <LinearProgress />}
      {summary.error && <Alert severity="error">{summary.error}</Alert>}

      {tab === 'statistics' && (
        <StatisticsTab stats={stats.data} quality={quality.data} versions={versionList} version={version} diff={diff.data} unit={unit} />
      )}
      {tab === 'samples' && (
        <SamplesTab datasetId={datasetId} version={version} classes={stats.data?.classes || []} isImage={summary.data?.modality === 'image'} />
      )}
      {tab === 'quality' && <QualityTab datasetId={datasetId} version={version} quality={quality.data} />}
      {tab === 'versions' && (
        <VersionsTab versions={versionList} selected={version} onSelect={setPicked} diff={diff.data} unit={unit} />
      )}
    </Box>
  );
}
