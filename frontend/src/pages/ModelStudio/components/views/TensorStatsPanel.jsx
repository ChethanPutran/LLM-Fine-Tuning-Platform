// The side panel of the tensor inspector: one node's output or parameter statistics, the histogram and, for
// attention nodes, the attention map of one head for one sample (GET .../inspections/{id}/attention).
import { useState } from 'react';
import { Alert, Box, MenuItem, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import KeyValueList from '../../../../components/ui/KeyValueList';
import StatusDot from '../../../../components/ui/StatusDot';
import Histogram from '../../../../components/ui/Histogram';
import Heatmap from '../../../../components/ui/Heatmap';
import { shapeText, useLoad } from './viewUtils.js';
import { getAttention } from '../../api.js';

const Section = ({ title, right, children }) => (
  <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
    <Box sx={{ display: 'flex', alignItems: 'center' }}>
      <Typography sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', textTransform: 'uppercase', letterSpacing: 0.4, flex: 1 }}>{title}</Typography>
      {right}
    </Box>
    {children}
  </Box>
);

const num = (v) => (typeof v === 'number' ? Number(v.toPrecision(3)).toString() : '—');

function Stats({ s }) {
  const bad = (s.nan_count || 0) + (s.inf_count || 0);
  return (
    <>
      <KeyValueList
        rows={[
          ['Shape', shapeText(s.shape)],
          ['dtype · device', `${s.dtype} · ${s.device}`],
          ['min / max', `${num(s.min)} / ${num(s.max)}`],
          ['mean / std', `${num(s.mean)} / ${num(s.std)}`],
          ['NaN / Inf', <StatusDot key="nan" size="small" status={bad ? 'failed' : 'completed'} label={bad ? `${s.nan_count} / ${s.inf_count}` : 'None'} />],
        ]}
      />
      {s.histogram?.counts?.length > 0 && (
        <Section title="Histogram">
          <Histogram binEdges={s.histogram.bin_edges} counts={s.histogram.counts} label={`Value distribution from ${num(s.min)} to ${num(s.max)}`} />
        </Section>
      )}
    </>
  );
}

function Attention({ graphId, inspection, nodeId, heads }) {
  const [head, setHead] = useState(0);
  const [sample, setSample] = useState(0);
  const map = useLoad(() => getAttention(graphId, inspection.id, { node: nodeId, head, sample, query: 'cls' }), `${inspection.id}|${nodeId}|${head}|${sample}`);
  const a = map.data;
  return (
    <Section title="Attention map · CLS → patches">
        <Box sx={{ display: 'flex', gap: 0.5 }}>
          <TextField select size="small" value={head} onChange={(e) => setHead(e.target.value)} sx={{ '& .MuiSelect-select': { py: 0.25, fontSize: 12 } }} aria-label="Head">
            {Array.from({ length: heads || 1 }, (_, i) => <MenuItem key={i} value={i}>head {i}</MenuItem>)}
          </TextField>
          <TextField select size="small" value={sample} onChange={(e) => setSample(e.target.value)} sx={{ '& .MuiSelect-select': { py: 0.25, fontSize: 12 } }} aria-label="Sample">
            {Array.from({ length: inspection.batch_size || 1 }, (_, i) => <MenuItem key={i} value={i}>sample {i}</MenuItem>)}
          </TextField>
        </Box>
      {map.error && <Alert severity="error">{map.error}</Alert>}
      {a?.values && <Heatmap values={a.values} cellTitle={(r, c, v) => `patch (${r}, ${c}): ${v.toFixed(2)}`} />}
      {a?.source_grid && a?.grid && (
        <Typography variant="caption" color="text.secondary">
          Pooled from {a.source_grid.join(' × ')} patches to {a.grid.join(' × ')}.
        </Typography>
      )}
    </Section>
  );
}

export default function TensorStatsPanel({ graphId, inspection, nodeId, onNode }) {
  const [tab, setTab] = useState('output');
  const [param, setParam] = useState('');
  const nodes = inspection?.nodes || {};
  const node = nodes[nodeId];
  const params = Object.keys(node?.params || {});
  const shownParam = params.includes(param) ? param : params[0];
  return (
    <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', gap: 1.5 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <TextField select size="small" label="Node" value={node ? nodeId : ''} onChange={(e) => onNode(e.target.value)} sx={{ flex: 1 }}>
          {Object.keys(nodes).map((k) => <MenuItem key={k} value={k}>{k}</MenuItem>)}
        </TextField>
        <ToggleButtonGroup size="small" exclusive value={tab} onChange={(_, v) => v && setTab(v)} sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1, fontSize: 12, textTransform: 'none' } }}>
          <ToggleButton value="params">Params</ToggleButton>
          <ToggleButton value="output">Output</ToggleButton>
        </ToggleButtonGroup>
      </Box>
      {!node && <Typography variant="body2" color="text.secondary">{Object.keys(nodes).length ? 'Pick a node on the graph or in the list.' : 'Run one batch to see each node\'s tensors.'}</Typography>}
      {node && tab === 'output' && <Stats s={node.output} />}
      {node && tab === 'params' && (
        params.length ? (
          <>
            <TextField select size="small" label="Parameter" value={shownParam} onChange={(e) => setParam(e.target.value)}>
              {params.map((p) => <MenuItem key={p} value={p}>{p}</MenuItem>)}
            </TextField>
            <Stats s={node.params[shownParam]} />
          </>
        ) : <Typography variant="body2" color="text.secondary">This node has no parameters.</Typography>
      )}
      {node?.has_attention && <Attention key={nodeId} graphId={graphId} inspection={inspection} nodeId={nodeId} heads={node.heads} />}
    </Box>
  );
}
