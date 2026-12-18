// Data sources (d21 "DataSources", /data-sources): browse public hubs and connected storage, search a hub with filters
// and fit notes, and import a result as a dataset or a new version of one.
import { useEffect, useMemo, useState } from 'react';
import { Alert, Box, Chip, InputAdornment, LinearProgress, TextField, Typography } from '@mui/material';
import { Search } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import SegmentedControl from '../../components/ui/SegmentedControl';
import ToolbarSelect from '../../components/ui/ToolbarSelect';
import useApiData from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { getConnections, getFilters, getProviders, searchHub } from './api';
import ImportDialog from './ImportDialog';
import ResultCard from './ResultCard';
import SourcesPane from './SourcesPane';

const TYPE_LABEL = { datasets: 'Datasets', models: 'Models' };

export default function DataSources() {
  const navigate = useNavigate();
  const providers = useApiData(getProviders);
  const connections = useApiData(getConnections);
  const providerList = useMemo(() => providers.data || [], [providers.data]);
  const [picked, setPicked] = useState(null);
  const provider = providerList.find((p) => p.id === picked)
    || providerList.find((p) => p.kind === 'hub' && p.status === 'available') || null;

  const [text, setText] = useState('');
  const [q, setQ] = useState('');
  useEffect(() => {
    const t = setTimeout(() => setQ(text.trim()), 400);
    return () => clearTimeout(t);
  }, [text]);
  const [typeChoice, setType] = useState(null);
  const type = typeChoice || provider?.result_types?.[0] || 'datasets';
  const [sortChoice, setSort] = useState(null);
  const sort = sortChoice || provider?.sort_options?.[0]?.value;

  const providerId = provider?.id;
  const filters = useApiData(() => providerId && getFilters(providerId, { q, type }), `${providerId}|${q}|${type}`);
  const [chosen, setChosen] = useState({ for: null, ids: [] });
  const activeFilters = chosen.for === filters.data ? chosen.ids : (filters.data || []).filter((f) => f.suggested).map((f) => f.id);
  const toggleFilter = (id) => setChosen({
    for: filters.data, ids: activeFilters.includes(id) ? activeFilters.filter((x) => x !== id) : [...activeFilters, id],
  });

  const filterKey = activeFilters.join(',');
  const results = useApiData(
    () => providerId && sort && searchHub(providerId, { q, type, sort, filters: activeFilters }),
    `${providerId}|${q}|${type}|${sort}|${filterKey}`,
  );
  const [selectedRef, setSelectedRef] = useState(null);
  const [importing, setImporting] = useState(null);

  const preview = [providers, connections, filters, results].some((r) => isPreview(r.data));
  const items = results.data?.items || [];

  return (
    <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: '250px minmax(0, 1fr)' }, alignItems: 'start', maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        {provider?.result_types?.length > 1 && (
          <SegmentedControl ariaLabel="Result type" value={type} onChange={setType}
                            options={provider.result_types.map((t) => ({ id: t, label: TYPE_LABEL[t] || t }))} />
        )}
        {provider && (
          <ToolbarSelect ariaLabel="Sort" value={sort} onChange={setSort} minWidth={170} options={provider.sort_options.map((o) => ({ id: o.value, label: o.label }))} />
        )}
      </ToolbarActions>

      <Panel title="Sources" bodySx={{ px: 1, pb: 1 }}>
        {providers.error && <Alert severity="error">{providers.error}</Alert>}
        <SourcesPane providers={providerList} connections={connections.data || []} selected={provider?.id} onSelect={setPicked} />
      </Panel>

      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, minWidth: 0 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
          <Typography sx={{ fontSize: 15, fontWeight: 600 }}>{provider?.name || 'Data sources'}</Typography>
          <TextField
            size="small" placeholder={`Search ${provider?.name || ''}`} value={text} onChange={(e) => setText(e.target.value)} disabled={!provider}
            sx={{ width: 340, '& .MuiInputBase-root': { height: 32, fontSize: 13 } }}
            slotProps={{ input: { startAdornment: <InputAdornment position="start"><Search sx={{ fontSize: 16 }} /></InputAdornment> } }}
          />
        </Box>
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center', pb: 1, borderBottom: 1, borderColor: 'divider' }}>
          {(filters.data || []).map((f) => (
            <Chip key={f.id} size="small" label={f.label} title={f.group} onClick={() => toggleFilter(f.id)}
                  color={activeFilters.includes(f.id) ? 'primary' : 'default'} variant={activeFilters.includes(f.id) ? 'filled' : 'outlined'} />
          ))}
          <Box sx={{ flexGrow: 1 }} />
          {results.data?.total != null && (
            <Typography variant="caption" color="text.secondary">{results.data.total.toLocaleString()} results</Typography>
          )}
        </Box>
        {results.loading && <LinearProgress />}
        {results.error && <Alert severity="error">{results.error}</Alert>}
        {!results.loading && !items.length && provider && <Typography color="text.secondary" variant="body2">No results.</Typography>}
        {!provider && !providers.loading && <Typography color="text.secondary" variant="body2">No public source is available.</Typography>}
        <Box sx={{ display: 'grid', gap: 1.5, gridTemplateColumns: 'repeat(auto-fill, minmax(270px, 1fr))' }}>
          {items.map((item) => (
            <ResultCard
              key={item.ref}
              item={item}
              selected={item.ref === selectedRef}
              onSelect={() => setSelectedRef(item.ref)}
              onImport={setImporting}
              onOpen={(imported) => navigate(`/datasets/${encodeURIComponent(imported.dataset_id)}`)}
            />
          ))}
        </Box>
        {type === 'models' && (
          <Alert severity="info">Model results are listed for reference; importing a model is done from the model import screen.</Alert>
        )}
      </Box>
      {importing && <ImportDialog providerId={provider.id} item={importing} onClose={() => setImporting(null)} />}
    </Box>
  );
}
