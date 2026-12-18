// Code view (d21 "CodeView"): the graph next to the generated model.py. Selecting a node highlights its code; the code
// can be edited and sent back with POST /model-studio/code-sync, which returns graph changes and custom-code regions.
import { useMemo, useState } from 'react';
import { Alert, Box, Button, CircularProgress, TextField, ToggleButton, ToggleButtonGroup, Typography } from '@mui/material';
import { isPreview } from '../../../../services/contractPreview';
import StatusDot from '../../../../components/ui/StatusDot';
import ViewFrame from '../../../../components/ui/ViewFrame';
import GraphPreview from './GraphPreview.jsx';
import CodeBlock from '../../../../components/ui/CodeBlock';
import { definitionView } from './graphView.js';
import { PLANNED_NOTICE, errorText, useLoad } from './viewUtils.js';
import { generateCode, getGraph, syncCode } from '../../api.js';
import { mainDefinitionName } from '../../mgirOps.js';

const FILE = 'model.py';

export default function CodeView({ onClose, pkg, graphId, catalog, report, selection, onReplace, onExport }) {
  const [layout, setLayout] = useState('split');
  const [selected, setSelected] = useState(selection);
  const [edit, setEdit] = useState(null); // the edited buffer, or null while reading
  const [sync, setSync] = useState({ running: false, result: null, error: null });
  const defName = mainDefinitionName(pkg);
  const pkgKey = useMemo(() => JSON.stringify(pkg), [pkg]);
  const code = useLoad(() => generateCode(pkg), report?.valid ? pkgKey : null);
  const meta = useLoad(() => getGraph(graphId), graphId || null);

  const generated = code.data?.files?.[FILE] || '';
  const buffer = edit ?? generated;
  const inSync = buffer === generated;
  const result = sync.result;
  const view = useMemo(
    () => definitionView(pkg, defName, { catalog, report, decorate: (k) => (k === selected ? { tone: 'selected' } : null) }),
    [pkg, defName, catalog, report, selected],
  );

  const where = code.data?.code_map?.[selected];
  const marks = {};
  (result?.custom_nodes || []).forEach((c) => {
    for (let n = c.start_line; n <= c.end_line; n += 1) marks[n] = 'warning';
  });
  if (where) Object.values(where).forEach((n) => { marks[n] = 'primary'; });

  const apply = () => {
    setSync({ running: true, result: null, error: null });
    syncCode({ package: pkg, definition: null, files: { [FILE]: buffer }, base_content_hash: code.data?.content_hash })
      .then((r) => setSync({ running: false, result: r, error: null }))
      .catch((err) => setSync({ running: false, result: null, error: errorText(err) }));
  };
  const preview = isPreview(result);

  const graphPane = <GraphPreview nodes={view.nodes} edges={view.edges} onNodeClick={setSelected} />;
  const codePane = (
    <Box sx={{ display: 'flex', flexDirection: 'column', minHeight: 0, height: '100%', bgcolor: 'background.paper' }}>
      <Box sx={{ height: 34, flexShrink: 0, borderBottom: 1, borderColor: 'divider', display: 'flex', alignItems: 'center', gap: 1.25, px: 1.75 }}>
        <Typography sx={{ fontFamily: 'monospace', fontSize: 12, fontWeight: 600 }}>{FILE}</Typography>
        <Typography variant="caption" color="text.secondary">
          {[code.data?.torch_version && `PyTorch ${code.data.torch_version}`, code.data?.class_name, code.data?.generator_version && `generator ${code.data.generator_version}`].filter(Boolean).join(' · ')}
        </Typography>
        <Box sx={{ flex: 1 }} />
        {selected && <Typography variant="caption" color="text.secondary">Selected: {selected}{where ? '' : ' (no code of its own)'}</Typography>}
        {edit === null ? (
          <Button size="small" onClick={() => setEdit(generated)} disabled={!generated}>Edit</Button>
        ) : (
          <>
            <Button size="small" onClick={() => setEdit(null)}>Discard edits</Button>
            <Button size="small" variant="contained" onClick={apply} disabled={inSync || sync.running}>Apply to Graph</Button>
          </>
        )}
      </Box>
      <Box sx={{ flex: 1, minHeight: 0 }}>
        {!report?.valid && <Alert severity="info" sx={{ m: 1.5 }}>Fix the errors in Problems to generate code.</Alert>}
        {code.loading && <Box sx={{ p: 2 }}><CircularProgress size={16} /></Box>}
        {code.error && <Alert severity="error" sx={{ m: 1.5 }}>{code.error}</Alert>}
        {generated && edit === null && <CodeBlock source={generated} marks={marks} focusLine={where && Math.min(...Object.values(where))} />}
        {edit !== null && (
          <TextField
            multiline
            fullWidth
            value={edit}
            onChange={(e) => setEdit(e.target.value)}
            slotProps={{ htmlInput: { spellCheck: false, 'aria-label': 'model.py source' } }}
            sx={{ height: '100%', '& .MuiInputBase-root': { height: '100%', alignItems: 'flex-start', fontFamily: 'monospace', fontSize: 12, overflow: 'auto', borderRadius: 0 } }}
          />
        )}
      </Box>
      {sync.error && <Alert severity="error" sx={{ m: 1.5 }}>{sync.error}</Alert>}
      {result && (
        <Box sx={{ borderTop: 1, borderColor: 'divider', p: 1.5, display: 'flex', flexDirection: 'column', gap: 1, maxHeight: '40%', overflow: 'auto' }}>
          {preview && <Alert severity="warning">{PLANNED_NOTICE} The result below is the contract example.</Alert>}
          {(result.custom_nodes || []).map((c) => (
            <Alert key={c.node_id} severity="warning" icon={false}>
              Lines {c.start_line}–{c.end_line} of {c.file} are a <b>custom code</b> block: {c.reason}, so it appears as one
              {' "'}Custom: {c.name}{'"'} node ({c.inputs.join(', ')} → {c.outputs.join(', ')}).
            </Alert>
          ))}
          <Typography sx={{ fontSize: 12, fontWeight: 600 }}>
            {result.in_sync ? 'The code maps to the graph with no changes.' : `${(result.changes || []).length} graph change(s)`}
          </Typography>
          {(result.changes || []).map((c, i) => (
            <Typography key={i} variant="caption" sx={{ display: 'block' }}>
              {c.kind} · {c.label}{c.setting ? ` · ${c.setting}` : ''}{c.before || c.after ? `: ${c.before ?? '—'} → ${c.after ?? '—'}` : ''}
            </Typography>
          ))}
          {!preview && result.package && Object.keys(result.package).length > 0 && (
            <Box><Button size="small" variant="contained" onClick={() => { onReplace(result.package); setEdit(null); setSync({ running: false, result: null, error: null }); }}>Use These Changes</Button></Box>
          )}
        </Box>
      )}
    </Box>
  );

  return (
    <ViewFrame
      onClose={onClose}
      title={pkg.name}
      subtitle={`${meta.data?.revision_count ? `rev ${meta.data.revision_count} · ` : graphId ? '' : 'not saved · '}${FILE} generated from the graph`}
      preview={preview}
      actions={
        <>
          <ToggleButtonGroup size="small" exclusive value={layout} onChange={(_, v) => v && setLayout(v)} sx={{ '& .MuiToggleButton-root': { py: 0.25, px: 1.25, fontSize: 12, textTransform: 'none' } }}>
            <ToggleButton value="graph">Graph</ToggleButton>
            <ToggleButton value="split">Split</ToggleButton>
            <ToggleButton value="code">Code</ToggleButton>
          </ToggleButtonGroup>
          <StatusDot status={inSync ? 'completed' : 'paused'} label={inSync ? 'In sync' : 'Edited, not applied'} />
          <Button size="small" variant="outlined" onClick={onExport} disabled={!report?.valid}>Export Project…</Button>
        </>
      }
    >
      {layout !== 'code' && <Box sx={{ flex: layout === 'graph' ? 1 : '0 0 45%', minWidth: 0, borderRight: 1, borderColor: 'divider' }}>{graphPane}</Box>}
      {layout !== 'graph' && <Box sx={{ flex: 1, minWidth: 0 }}>{codePane}</Box>}
    </ViewFrame>
  );
}
