// The sampled preview at one step (POST /data-pipelines/{id}/previews): before/after samples, the schema and the
// column statistics.
import { useState } from 'react';
import { Box, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { Panel } from '../../components/ui';
import SegmentedControl from '../../components/ui/SegmentedControl.jsx';
import { previewFileUrl } from './api';

const VIEWS = [{ id: 'samples', label: 'Samples' }, { id: 'schema', label: 'Schema' }, { id: 'stats', label: 'Stats' }];

function Sample({ pipelineId, previewId, sample }) {
  const file = sample.after_file || sample.before_file;
  const values = Object.entries(sample.fields || {}).map(([k, v]) => `${k}: ${v}`).join(' · ');
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 0.4, width: 96 }}>
      <Box
        role="img"
        aria-label={values || sample.id}
        sx={{
          width: 92, height: 70, borderRadius: '6px', bgcolor: 'action.hover', backgroundSize: 'cover', backgroundPosition: 'center',
          backgroundImage: file ? `url("${previewFileUrl(pipelineId, previewId, file)}")` : 'none',
        }}
      />
      {sample.label && <Typography variant="caption">{sample.label}</Typography>}
      {values && <Typography variant="caption" noWrap sx={{ maxWidth: 96 }}>{values}</Typography>}
    </Box>
  );
}

const statText = (s) => {
  if (s.counts) return Object.entries(s.counts).map(([k, v]) => `${k} ${v.toLocaleString()}`).join(' · ');
  return ['min', 'max', 'mean'].filter((k) => typeof s[k] === 'number').map((k) => `${k} ${s[k]}`).join(' · ');
};

export default function PreviewPane({ pipelineId, preview, nodeTitle }) {
  const [view, setView] = useState('samples');
  return (
    <Panel
      title={`Preview after "${nodeTitle}"`}
      actions={(
        <>
          <Typography variant="caption">{preview.samples.length} of {preview.sampled_rows.toLocaleString()} sampled rows · before → after</Typography>
          <SegmentedControl ariaLabel="Preview view" value={view} options={VIEWS} onChange={setView} />
        </>
      )}
    >
      {view === 'samples' && (
        <Box sx={{ display: 'flex', gap: 1.25, flexWrap: 'wrap' }}>
          {preview.samples.map((s) => <Sample key={s.id} pipelineId={pipelineId} previewId={preview.preview_id} sample={s} />)}
        </Box>
      )}
      {view === 'schema' && (
        <Table size="small" aria-label="Schema">
          <TableHead><TableRow><TableCell>Name</TableCell><TableCell>Role</TableCell><TableCell>Type</TableCell><TableCell>Shape</TableCell></TableRow></TableHead>
          <TableBody>
            {preview.schema.map((f) => (
              <TableRow key={f.name}><TableCell>{f.name}</TableCell><TableCell>{f.role}</TableCell><TableCell>{f.dtype}</TableCell><TableCell>[{f.shape.join(', ')}]</TableCell></TableRow>
            ))}
          </TableBody>
        </Table>
      )}
      {view === 'stats' && (
        <Table size="small" aria-label="Column statistics">
          <TableHead><TableRow><TableCell>Column</TableCell><TableCell>Kind</TableCell><TableCell>Values</TableCell><TableCell align="right">Missing</TableCell></TableRow></TableHead>
          <TableBody>
            {preview.stats.map((s) => (
              <TableRow key={s.name}><TableCell>{s.name}</TableCell><TableCell>{s.kind}</TableCell><TableCell>{statText(s)}</TableCell><TableCell align="right">{s.missing ?? '—'}</TableCell></TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </Panel>
  );
}
