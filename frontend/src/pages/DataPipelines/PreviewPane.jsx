// The sampled preview at one step (POST /data-pipelines/{id}/previews, or the pipeline's cached latest_preview): the
// before/after samples, the schema and the column statistics, in a band under the graph (DataPipeline design).
import { useState } from 'react';
import { Box, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import SegmentedControl from '../../components/ui/SegmentedControl.jsx';
import { previewFileUrl } from './api';

const VIEWS = [{ id: 'samples', label: 'Samples' }, { id: 'schema', label: 'Schema' }, { id: 'stats', label: 'Stats' }];

function Sample({ pipelineId, previewId, sample }) {
  const file = sample.after_file || sample.before_file;
  const image = sample.thumbnail_url || (file ? previewFileUrl(pipelineId, previewId, file) : null);
  const values = Object.entries(sample.fields || {}).map(([k, v]) => `${k}: ${v}`).join(' · ');
  return (
    <Box title={values || undefined} sx={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '3px' }}>
      <Box
        role="img"
        aria-label={values || sample.id}
        sx={{
          width: 92, height: 70, borderRadius: '6px', bgcolor: image ? 'transparent' : 'action.hover', backgroundSize: 'cover',
          backgroundPosition: 'center', backgroundImage: image ? `url("${image}")` : 'none',
        }}
      />
      {sample.label && <Typography sx={{ fontSize: 11, color: 'text.secondary', lineHeight: 'normal' }}>{sample.label}</Typography>}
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
    <Box component="section" aria-label="Preview" sx={{ borderTop: 1, borderColor: 'divider', p: '12px 16px', display: 'flex', flexDirection: 'column', gap: '8px', lineHeight: 'normal' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <Typography component="h2" sx={{ fontSize: 13, fontWeight: 600, lineHeight: 'normal' }}>{`Preview after "${nodeTitle}"`}</Typography>
        <Typography sx={{ fontSize: 11, color: 'text.secondary', lineHeight: 'normal' }}>
          {`${preview.samples.length} of ${preview.sampled_rows.toLocaleString()} sampled rows · before → after`}
        </Typography>
        <Box sx={{ flexGrow: 1 }} />
        <SegmentedControl variant="pill" ariaLabel="Preview view" value={view} options={VIEWS} onChange={setView} />
      </Box>
      {view === 'samples' && (
        <Box sx={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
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
    </Box>
  );
}
