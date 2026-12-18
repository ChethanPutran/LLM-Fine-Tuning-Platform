// Inspector (d10 §6): parameter form generated from the component's JSON Schema, graph input types, graph summary.
import { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  Divider,
  FormControlLabel,
  IconButton,
  Link,
  MenuItem,
  Switch,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import {
  Add,
  AutoFixHigh,
  DeleteOutline,
  Functions,
  OpenInNew,
  Edit as EditIcon,
  UnfoldLess,
  UnfoldMore,
  Visibility,
} from '@mui/icons-material';
import {
  DEFINITION_PARAM_TYPES,
  IDENTIFIER,
  GRAPH_IN,
  GRAPH_OUT,
  definitionRole,
  editingName,
} from '../mgirOps.js';
import { formatBytes } from '../../../utils/format';

/** Text input that keeps its own draft and commits on blur or Enter. Re-keyed when the stored value changes. */
const DraftField = ({ value, onCommit, error, helperText, ...props }) => {
  const [draft, setDraft] = useState(value ?? '');
  const commit = () => {
    if (String(draft) !== String(value ?? '')) onCommit(draft);
  };
  return (
    <TextField
      size="small"
      fullWidth
      value={draft}
      error={Boolean(error)}
      helperText={error || helperText}
      onChange={(e) => setDraft(e.target.value)}
      onBlur={commit}
      onKeyDown={(e) => {
        if (e.key === 'Enter') e.target.blur();
      }}
      {...props}
    />
  );
};

const parseInts = (text) =>
  String(text)
    .split(/[,\s]+/)
    .filter(Boolean)
    .map((t) => Number(t));

const toText = (value) => (Array.isArray(value) ? value.join(', ') : value ?? '');

/** Convert the text a user typed into the value the schema expects; invalid text is kept so the validator reports it. */
const parseValue = (kind, text) => {
  const raw = String(text).trim();
  if (raw === '') return undefined;
  if (raw.startsWith('=')) return raw;
  if (kind === 'int' || kind === 'optional_int' || kind === 'float') {
    const n = Number(raw);
    return Number.isNaN(n) ? raw : n;
  }
  if (kind === 'padding' && (raw === 'same' || raw === 'valid')) return raw;
  if (kind === 'int_or_pair' || kind === 'padding') {
    const ints = parseInts(raw);
    if (ints.some(Number.isNaN)) return raw;
    return ints.length === 1 ? ints[0] : ints;
  }
  if (kind === 'int_list') {
    const ints = parseInts(raw);
    return ints.some(Number.isNaN) ? raw : ints;
  }
  return raw;
};

const inferredValue = (inferFrom, node, report) => {
  if (!inferFrom || !report) return undefined;
  const [port, axisText] = inferFrom.split(':');
  const edge = report.edges?.find((e) => e.dst === `${node.id}:${port}`);
  const example = edge?.type?.example;
  if (!example) return undefined;
  const axis = Number(axisText);
  const value = example[axis < 0 ? example.length + axis : axis];
  return typeof value === 'number' ? value : undefined;
};

const ParamField = ({ name, prop, required, node, report, problems, onChange }) => {
  const kind = prop['x-kind'];
  const value = node.params?.[name];
  const isExpression = typeof value === 'string' && value.startsWith('=');
  const shown = value === undefined ? prop.default : value;
  const problem = problems.find((d) => d.param === name);
  const label = `${name}${required ? ' *' : ''}`;
  const auto = inferredValue(prop['x-infer-from'], node, report);

  if (kind === 'bool' && !isExpression) {
    return (
      <Tooltip title={prop.description || ''} placement="left">
        <FormControlLabel
          control={<Switch size="small" checked={Boolean(shown)} onChange={(e) => onChange(name, e.target.checked)} />}
          label={<Typography variant="body2">{name}</Typography>}
        />
      </Tooltip>
    );
  }
  if (kind === 'enum' && !isExpression) {
    return (
      <TextField
        select
        size="small"
        fullWidth
        label={label}
        value={shown ?? ''}
        helperText={problem?.message || prop.description}
        error={Boolean(problem)}
        onChange={(e) => onChange(name, e.target.value)}
      >
        {(prop.enum || []).map((option) => (
          <MenuItem key={option} value={option}>
            {option}
          </MenuItem>
        ))}
      </TextField>
    );
  }
  return (
    <Box sx={{ display: 'flex', gap: 0.5, alignItems: 'flex-start' }}>
      <DraftField
        key={`${node.id}.${name}.${JSON.stringify(value)}`}
        label={label}
        value={toText(shown)}
        placeholder={isExpression ? '=expression' : undefined}
        error={problem?.message}
        helperText={prop.description}
        onCommit={(text) => onChange(name, parseValue(kind, text))}
        slotProps={{ input: { sx: { fontFamily: isExpression ? 'monospace' : undefined } } }}
      />
      {auto !== undefined && auto !== value && (
        <Tooltip title={`Use ${auto} from the incoming shape`}>
          <IconButton size="small" onClick={() => onChange(name, auto)} sx={{ mt: 0.5 }}>
            <AutoFixHigh fontSize="small" />
          </IconButton>
        </Tooltip>
      )}
      <Tooltip title={isExpression ? 'Use a literal value' : 'Use an expression (=...)'}>
        <IconButton
          size="small"
          color={isExpression ? 'primary' : 'default'}
          sx={{ mt: 0.5 }}
          onClick={() => onChange(name, isExpression ? prop.default : `=${toText(shown)}`)}
        >
          <Functions fontSize="small" />
        </IconButton>
      </Tooltip>
    </Box>
  );
};

const ShapeList = ({ outputs }) =>
  Object.entries(outputs || {}).map(([port, t]) => (
    <Box key={port} sx={{ display: 'flex', gap: 1, alignItems: 'center', mb: 0.5 }}>
      <Typography variant="caption" sx={{ minWidth: 40 }}>
        {port}
      </Typography>
      <Chip size="small" label={`${t.dtype} ${t.label}`} sx={{ fontFamily: 'monospace' }} />
      <Typography variant="caption" sx={{ color: 'text.secondary', fontFamily: 'monospace' }}>
        [{t.shape.join(', ')}]
      </Typography>
    </Box>
  ));

const NodeInspector = ({
  node,
  manifest,
  report,
  problems,
  taken,
  onParam,
  onRename,
  onDelete,
  onOpen,
  onExpand,
  peeking,
  onPeek,
}) => {
  const schema = manifest?.params_schema || { properties: {}, required: [] };
  const order = schema['x-order'] || Object.keys(schema.properties || {});
  const info = report?.nodes?.[node.id];
  const nodeProblems = problems.filter((d) => !d.param);
  return (
    <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
      <Box>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {manifest?.label || node.op}
          </Typography>
          <Tooltip title="Delete node (Del)">
            <IconButton size="small" onClick={onDelete}>
              <DeleteOutline fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
        <Typography variant="caption" sx={{ color: 'text.secondary', display: 'block' }}>
          {manifest?.summary || `Unknown component ${node.op}`}
        </Typography>
        {manifest?.docs_url && (
          <Link href={manifest.docs_url} target="_blank" rel="noreferrer" variant="caption">
            PyTorch docs <OpenInNew sx={{ fontSize: 12, verticalAlign: 'middle' }} />
          </Link>
        )}
        {manifest?.subgraph && (
          <Box sx={{ display: 'flex', gap: 1, mt: 1, flexWrap: 'wrap' }}>
            <Button size="small" variant="outlined" startIcon={<EditIcon />} onClick={onOpen}>
              Edit {node.op}
            </Button>
            <Tooltip title="Show the subgraph's nodes here, read-only, without changing the graph">
              <Button size="small" startIcon={peeking ? <UnfoldLess /> : <Visibility />} onClick={onPeek}>
                {peeking ? 'Collapse' : 'Show inside'}
              </Button>
            </Tooltip>
            <Tooltip title="Replace this instance with a copy of the subgraph's nodes (changes the graph; undo with Ctrl+Z)">
              <Button size="small" startIcon={<UnfoldMore />} onClick={onExpand}>
                Inline
              </Button>
            </Tooltip>
          </Box>
        )}
      </Box>
      <DraftField
        key={`id.${node.id}`}
        label="Node id (Python attribute name)"
        value={node.id}
        onCommit={(text) => {
          const name = text.trim();
          if (IDENTIFIER.test(name) && !taken.has(name)) onRename(name);
        }}
        helperText="Lower case letters, digits and _; unique in the graph"
      />
      {nodeProblems.map((d, i) => (
        <Alert key={i} severity={d.severity === 'warning' ? 'warning' : 'error'} sx={{ py: 0 }}>
          {d.message}
        </Alert>
      ))}
      <Divider textAlign="left">
        <Typography variant="caption">Parameters</Typography>
      </Divider>
      {order.length === 0 && (
        <Typography variant="body2" sx={{ color: 'text.secondary' }}>
          No parameters.
        </Typography>
      )}
      {order.map((name) => (
        <ParamField
          key={name}
          name={name}
          prop={schema.properties[name]}
          required={(schema.required || []).includes(name)}
          node={node}
          report={report}
          problems={problems}
          onChange={onParam}
        />
      ))}
      {info && (
        <>
          <Divider textAlign="left">
            <Typography variant="caption">Outputs</Typography>
          </Divider>
          <ShapeList outputs={info.outputs} />
          {info.params != null && (
            <Typography variant="caption" sx={{ color: 'text.secondary' }}>
              {info.params.toLocaleString()} parameters
            </Typography>
          )}
        </>
      )}
    </Box>
  );
};

const symbolsIn = (shape) =>
  [...new Set((shape || []).flatMap((d) => (typeof d === 'string' ? d.match(/[A-Za-z_][A-Za-z0-9_]*/g) || [] : [])))];

const InputInspector = ({ port, dtypes, symbols, report, onRename, onType, onSymbol, onDelete, taken }) => {
  const shape = port.type?.shape || [];
  const problems = (report?.diagnostics || []).filter((d) => d.port === port.name && !d.node);
  return (
    <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
          Graph input
        </Typography>
        <IconButton size="small" onClick={onDelete}>
          <DeleteOutline fontSize="small" />
        </IconButton>
      </Box>
      <DraftField
        key={`in.${port.name}`}
        label="Name (forward() argument)"
        value={port.name}
        onCommit={(text) => {
          const name = text.trim();
          if (IDENTIFIER.test(name) && !taken.has(name)) onRename(name);
        }}
      />
      <TextField
        select
        size="small"
        label="dtype"
        value={port.type?.dtype || 'float32'}
        onChange={(e) => onType({ dtype: e.target.value })}
      >
        {dtypes.map((d) => (
          <MenuItem key={d} value={d}>
            {d}
          </MenuItem>
        ))}
      </TextField>
      <DraftField
        key={`shape.${port.name}.${JSON.stringify(shape)}`}
        label="Shape"
        value={shape.join(', ')}
        helperText="Integers or symbols, e.g. B, 3, H, W. B is the batch."
        onCommit={(text) =>
          onType({
            shape: String(text)
              .split(',')
              .map((t) => t.trim())
              .filter(Boolean)
              .map((t) => (/^\d+$/.test(t) ? Number(t) : t)),
          })
        }
      />
      {problems.map((d, i) => (
        <Alert key={i} severity="error" sx={{ py: 0 }}>
          {d.message}
        </Alert>
      ))}
      {symbolsIn(shape).length > 0 && (
        <>
          <Divider textAlign="left">
            <Typography variant="caption">Example sizes (for shapes and estimates)</Typography>
          </Divider>
          {symbolsIn(shape).map((name) => (
            <DraftField
              key={`sym.${name}.${symbols?.[name]?.example}`}
              label={name}
              type="number"
              value={symbols?.[name]?.example ?? report?.symbols?.[name] ?? ''}
              onCommit={(text) => {
                const n = Number(text);
                if (Number.isInteger(n) && n > 0) onSymbol(name, n);
              }}
            />
          ))}
        </>
      )}
    </Box>
  );
};

const OutputInspector = ({ port, report, onRename, onDelete, taken }) => (
  <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
        Graph output
      </Typography>
      <IconButton size="small" onClick={onDelete}>
        <DeleteOutline fontSize="small" />
      </IconButton>
    </Box>
    <DraftField
      key={`out.${port.name}`}
      label="Name"
      value={port.name}
      onCommit={(text) => {
        const name = text.trim();
        if (IDENTIFIER.test(name) && !taken.has(name)) onRename(name);
      }}
    />
    {report?.outputs?.[port.name] ? (
      <ShapeList outputs={{ [port.name]: report.outputs[port.name] }} />
    ) : (
      <Typography variant="body2" sx={{ color: 'text.secondary' }}>
        Connect the last node to this output.
      </Typography>
    )}
  </Box>
);

const GraphSummary = ({ pkg, report, onRename }) => {
  const s = report?.summary;
  return (
    <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
        Model
      </Typography>
      <DraftField
        key={`name.${pkg.name}`}
        label="Model name"
        value={pkg.name}
        onCommit={(text) => text.trim() && onRename(text.trim())}
        helperText="Used for the generated class name"
      />
      {s && (
        <Box sx={{ display: 'grid', gridTemplateColumns: 'auto 1fr', columnGap: 2, rowGap: 0.5 }}>
          <Typography variant="body2" sx={{ color: 'text.secondary' }}>Parameters</Typography>
          <Typography variant="body2">{s.parameters.toLocaleString()}</Typography>
          <Typography variant="body2" sx={{ color: 'text.secondary' }}>Weights</Typography>
          <Typography variant="body2">{formatBytes(s.weights_bytes)}</Typography>
          <Typography variant="body2" sx={{ color: 'text.secondary' }}>Activations</Typography>
          <Typography variant="body2">
            {s.activation_bytes == null ? '—' : formatBytes(s.activation_bytes)}
            {s.batch_example ? ` at B = ${s.batch_example}` : ''}
          </Typography>
          <Typography variant="body2" sx={{ color: 'text.secondary' }}>Training memory</Typography>
          <Typography variant="body2">
            {s.training_bytes_estimate == null ? '—' : `≈ ${formatBytes(s.training_bytes_estimate)}`}
          </Typography>
        </Box>
      )}
      {s?.note && (
        <Typography variant="caption" sx={{ color: 'text.secondary' }}>
          {s.note}
        </Typography>
      )}
      <Typography variant="caption" sx={{ color: 'text.secondary' }}>
        Select a node to edit it. Connect ports by dragging from a bottom handle to a top handle.
      </Typography>
    </Box>
  );
};

const parseDefault = (type, text) => {
  const t = String(text).trim();
  if (t === '') return { value: undefined };
  if (type === 'bool') {
    if (t === 'true' || t === 'false') return { value: t === 'true' };
    return { error: 'true or false' };
  }
  const n = Number(t);
  if (!Number.isFinite(n)) return { error: 'a number' };
  if (type === 'int' && !Number.isInteger(n)) return { error: 'a whole number' };
  return { value: n };
};

/** Parameters of a reusable subgraph: instances set them, expressions (`=name`) inside use them (d09 §4.2). */
const DefinitionParams = ({ name, definition, onChange }) => {
  const params = definition.params || [];
  const [errors, setErrors] = useState({});
  const update = (index, patch, rename = null) =>
    onChange(
      params.map((p, i) => (i === index ? { ...p, ...patch } : p)),
      rename,
    );
  const freeName = () => {
    const used = new Set(params.map((p) => p.name));
    for (let i = 1; ; i += 1) if (!used.has(`p${i}`)) return `p${i}`;
  };
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1 }}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
          Parameters
        </Typography>
        <Button
          size="small"
          startIcon={<Add />}
          onClick={() => onChange([...params, { name: freeName(), type: 'int', default: 1 }])}
        >
          Add
        </Button>
      </Box>
      {params.length === 0 && (
        <Typography variant="caption" sx={{ color: 'text.secondary' }}>
          No parameters. Add one, then use it in a node field as an expression, for example <code>=width</code> or{' '}
          <code>=2*width</code>; each instance of {name} sets its own value.
        </Typography>
      )}
      {params.map((p, i) => {
        const others = new Set(params.filter((_, j) => j !== i).map((q) => q.name));
        return (
          <Box key={`${i}.${p.name}`} sx={{ border: 1, borderColor: 'divider', borderRadius: 1, p: 1, display: 'grid', gap: 1 }}>
            <Box sx={{ display: 'flex', gap: 1 }}>
              <DraftField
                label="Name"
                value={p.name}
                error={errors[`name.${i}`]}
                onCommit={(text) => {
                  const next = text.trim();
                  const problem = !IDENTIFIER.test(next)
                    ? 'lower-case letters, digits and _'
                    : others.has(next)
                      ? 'already used'
                      : null;
                  setErrors((e) => ({ ...e, [`name.${i}`]: problem }));
                  if (!problem) update(i, { name: next }, { from: p.name, to: next });
                }}
                sx={{ flex: 1 }}
              />
              <TextField
                select
                size="small"
                label="Type"
                value={p.type || 'int'}
                onChange={(e) => update(i, { type: e.target.value, default: undefined })}
                sx={{ width: 90 }}
              >
                {DEFINITION_PARAM_TYPES.map((t) => (
                  <MenuItem key={t} value={t}>
                    {t}
                  </MenuItem>
                ))}
              </TextField>
              <Tooltip title="Remove the parameter (instances drop their value)">
                <IconButton size="small" onClick={() => onChange(params.filter((_, j) => j !== i))}>
                  <DeleteOutline fontSize="small" />
                </IconButton>
              </Tooltip>
            </Box>
            <DraftField
              key={`default.${p.type}.${String(p.default)}`}
              label="Default"
              value={p.default === undefined ? '' : String(p.default)}
              error={errors[`default.${i}`]}
              helperText="Empty: every instance must set it"
              onCommit={(text) => {
                const parsed = parseDefault(p.type || 'int', text);
                setErrors((e) => ({ ...e, [`default.${i}`]: parsed.error ? `Expected ${parsed.error}` : null }));
                if (!parsed.error) update(i, { default: parsed.value });
              }}
            />
            <DraftField label="Description" value={p.doc || ''} onCommit={(text) => update(i, { doc: text.trim() })} />
          </Box>
        );
      })}
    </Box>
  );
};

const DefinitionSummary = ({ name, definition, onParams }) => (
  <Box sx={{ p: 1.5, display: 'flex', flexDirection: 'column', gap: 1.25 }}>
    <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
      Subgraph {name}
    </Typography>
    <Typography variant="caption" sx={{ color: 'text.secondary' }}>
      {definition.inputs.length} input(s), {definition.nodes.length} node(s), {definition.outputs.length} output(s).
      Changes apply to every instance.
    </Typography>
    <Divider />
    <DefinitionParams name={name} definition={definition} onChange={onParams} />
  </Box>
);

const Inspector = ({ pkg, definition, selection, multiple = 0, catalog, report, handlers, openInstances }) => {
  const taken = new Set([
    ...definition.nodes.map((n) => n.id),
    ...definition.inputs.map((p) => p.name),
    ...definition.outputs.map((p) => p.name),
  ]);
  if (multiple) {
    return (
      <Box sx={{ p: 1.5 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
          {multiple} items selected
        </Typography>
        <Typography variant="body2" sx={{ color: 'text.secondary' }}>
          Use Group in the toolbar to move the selected nodes into a reusable subgraph, or Delete to remove them.
        </Typography>
      </Box>
    );
  }
  if (!selection) {
    const name = editingName(pkg);
    if (!definitionRole(pkg, name)) {
      return (
        <DefinitionSummary
          name={name}
          definition={definition}
          onParams={(params, rename) => handlers.setDefinitionParams(name, params, rename)}
        />
      );
    }
    return <GraphSummary pkg={pkg} report={report} onRename={handlers.renameModel} />;
  }

  if (selection.startsWith(`${GRAPH_IN}:`)) {
    const name = selection.slice(GRAPH_IN.length + 1);
    const port = definition.inputs.find((p) => p.name === name);
    if (!port) return null;
    return (
      <InputInspector
        port={port}
        dtypes={catalog.dtypes}
        symbols={pkg.symbols}
        report={report}
        taken={taken}
        onRename={(n) => handlers.renamePort(GRAPH_IN, name, n)}
        onType={(t) => handlers.setInputType(name, t)}
        onSymbol={handlers.setSymbol}
        onDelete={() => handlers.remove([selection])}
      />
    );
  }
  if (selection.startsWith(`${GRAPH_OUT}:`)) {
    const name = selection.slice(GRAPH_OUT.length + 1);
    const port = definition.outputs.find((p) => p.name === name);
    if (!port) return null;
    return (
      <OutputInspector
        port={port}
        report={report}
        taken={taken}
        onRename={(n) => handlers.renamePort(GRAPH_OUT, name, n)}
        onDelete={() => handlers.remove([selection])}
      />
    );
  }
  const node = definition.nodes.find((n) => n.id === selection);
  if (!node) return null;
  const problems = (report?.diagnostics || []).filter((d) => d.node === node.id);
  return (
    <NodeInspector
      key={node.id}
      node={node}
      manifest={catalog.byId[node.op]}
      report={report}
      problems={problems}
      taken={taken}
      onParam={(name, value) => handlers.setParam(node.id, name, value)}
      onRename={(n) => handlers.renameNode(node.id, n)}
      onDelete={() => handlers.remove([node.id])}
      onOpen={() => handlers.openDefinition(node.op)}
      onExpand={() => handlers.expand(node.id)}
      peeking={Boolean(openInstances?.has(node.id))}
      onPeek={() => handlers.togglePeek(node.id)}
    />
  );
};

export default Inspector;

