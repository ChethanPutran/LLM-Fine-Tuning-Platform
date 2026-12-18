// The samples of a version, filterable by label, paged; text and table data fall back to the first records.
import { useCallback, useState } from 'react';
import { Box, Button, Chip, LinearProgress, Typography } from '@mui/material';
import { FileDetails, Panel } from '../../../components/ui';
import useApiData from '../../../hooks/useApiData';
import { getDetails, getSamples } from '../api';
import SampleGrid from './SampleGrid';

export default function SamplesTab({ datasetId, version, classes, isImage }) {
  const [label, setLabel] = useState('');
  const [more, setMore] = useState({ key: null, items: [], cursor: null });
  const key = `${version}|${label}`;
  const loadSamples = useCallback(() => getSamples(datasetId, { version, label }), [datasetId, version, label]);
  const samples = useApiData(loadSamples);
  const loadDetails = useCallback(() => (isImage ? Promise.resolve(null) : getDetails(datasetId)), [datasetId, isImage]);
  const details = useApiData(loadDetails);
  const extra = more.key === key ? more : { items: [], cursor: null };
  const items = [...(samples.data?.items || []), ...extra.items];
  const nextCursor = extra.cursor ?? samples.data?.next_cursor;

  const loadMore = async () => {
    const page = await getSamples(datasetId, { version, label, cursor: nextCursor });
    setMore({ key, items: [...extra.items, ...(page.items || [])], cursor: page.next_cursor || null });
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
      {classes.length > 0 && (
        <Box sx={{ display: 'flex', gap: 0.75, flexWrap: 'wrap' }}>
          <Chip size="small" label="All" color={label ? 'default' : 'primary'} variant={label ? 'outlined' : 'filled'} onClick={() => setLabel('')} />
          {classes.map((c) => (
            <Chip key={c.name} size="small" label={`${c.name} · ${c.count.toLocaleString()}`} color={label === c.name ? 'primary' : 'default'}
                  variant={label === c.name ? 'filled' : 'outlined'} onClick={() => setLabel(c.name)} />
          ))}
        </Box>
      )}
      <Panel title="Samples">
        {samples.loading && <LinearProgress />}
        {samples.error && <Typography color="error" variant="body2">{samples.error}</Typography>}
        {items.length > 0 ? <SampleGrid items={items} /> : !samples.loading && <Typography variant="body2" color="text.secondary">No samples.</Typography>}
        {nextCursor && <Button size="small" sx={{ mt: 1 }} onClick={loadMore}>Show more</Button>}
      </Panel>
      {!isImage && details.data && (
        <Panel title="First records"><FileDetails details={details.data} /></Panel>
      )}
    </Box>
  );
}
