// Canvas nodes for Model Studio: a library component, a graph input and a graph output (d10 §5).
import { memo } from 'react';
import { Handle, Position } from '@xyflow/react';
import { Box, Chip, Tooltip, Typography } from '@mui/material';

const severityColor = { error: '#dc2626', warning: '#d97706' };

const formatValue = (value) => {
  if (Array.isArray(value)) return `(${value.join(', ')})`;
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  return String(value);
};

const handleStyle = (index, count) => ({
  left: `${((index + 1) / (count + 1)) * 100}%`,
  width: 10,
  height: 10,
  background: '#475569',
});

const PortLabels = ({ ports, top }) =>
  ports.length > 1 ? (
    <Box sx={{ display: 'flex', justifyContent: 'space-around', px: 1, [top ? 'mb' : 'mt']: 0.25 }}>
      {ports.map((p) => (
        <Typography key={p.name} variant="caption" sx={{ fontSize: 10, color: 'text.secondary' }}>
          {p.name}
        </Typography>
      ))}
    </Box>
  ) : null;

export const ComponentNode = memo(({ data, selected }) => {
  const { node, manifest, info, severity } = data;
  const color = manifest?.ui?.color || '#64748b';
  const inputs = manifest?.inputs || [];
  const outputs = manifest?.outputs || [];
  const inline = (manifest?.ui?.inline_params || []).filter((k) => node.params?.[k] !== undefined);
  const outShapes = info?.outputs || {};
  const border = severity ? severityColor[severity] : selected ? '#2563eb' : 'divider';

  return (
    <Box
      sx={{
        minWidth: 180,
        bgcolor: 'background.paper',
        border: 2,
        borderColor: border,
        borderRadius: 1.5,
        boxShadow: selected ? 4 : 1,
        overflow: 'hidden',
      }}
    >
      {inputs.map((p, i) => (
        <Handle
          key={p.name}
          id={p.name}
          type="target"
          position={Position.Top}
          style={handleStyle(i, inputs.length)}
        />
      ))}
      <PortLabels ports={inputs} top />
      <Box sx={{ display: 'flex' }}>
        <Box sx={{ width: 6, bgcolor: color, flexShrink: 0 }} />
        <Box sx={{ px: 1.25, py: 0.75, flex: 1 }}>
          <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1, justifyContent: 'space-between' }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 700, lineHeight: 1.2 }}>
              {manifest?.label || node.op}
            </Typography>
            <Typography variant="caption" sx={{ color: 'text.secondary', fontFamily: 'monospace' }}>
              {node.id}
            </Typography>
          </Box>
          {inline.length > 0 && (
            <Typography variant="caption" sx={{ display: 'block', color: 'text.secondary' }}>
              {inline.map((k) => `${k}=${formatValue(node.params[k])}`).join(' · ')}
            </Typography>
          )}
          {info?.params ? (
            <Typography variant="caption" sx={{ display: 'block', color: 'text.disabled', fontSize: 10 }}>
              {info.params.toLocaleString()} params
            </Typography>
          ) : null}
        </Box>
      </Box>
      <PortLabels ports={outputs} />
      {outputs.map((p, i) => (
        <Tooltip key={p.name} title={outShapes[p.name] ? `${p.name}: ${outShapes[p.name].label}` : p.name}>
          <Handle
            id={p.name}
            type="source"
            position={Position.Bottom}
            style={handleStyle(i, outputs.length)}
          />
        </Tooltip>
      ))}
    </Box>
  );
});
ComponentNode.displayName = 'ComponentNode';

const IOBox = ({ label, sublabel, selected, severity, children }) => (
  <Box
    sx={{
      px: 1.5,
      py: 0.75,
      minWidth: 140,
      borderRadius: 5,
      border: 2,
      borderColor: severity ? severityColor[severity] : selected ? '#2563eb' : '#94a3b8',
      bgcolor: 'background.paper',
      textAlign: 'center',
    }}
  >
    {children}
    <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
      {label}
    </Typography>
    {sublabel && (
      <Chip size="small" label={sublabel} sx={{ height: 18, fontSize: 10, fontFamily: 'monospace' }} />
    )}
  </Box>
);

export const GraphInputNode = memo(({ data, selected }) => {
  const { port, described, severity } = data;
  const declared = port.type ? `${port.type.dtype} [${(port.type.shape || []).join(', ')}]` : 'type?';
  return (
    <IOBox label={`input · ${port.name}`} sublabel={described?.label || declared} selected={selected} severity={severity}>
      <Handle id={port.name} type="source" position={Position.Bottom} style={handleStyle(0, 1)} />
    </IOBox>
  );
});
GraphInputNode.displayName = 'GraphInputNode';

export const GraphOutputNode = memo(({ data, selected }) => {
  const { port, described, severity } = data;
  return (
    <IOBox label={`output · ${port.name}`} sublabel={described?.label} selected={selected} severity={severity}>
      <Handle id={port.name} type="target" position={Position.Top} style={handleStyle(0, 1)} />
    </IOBox>
  );
});
GraphOutputNode.displayName = 'GraphOutputNode';

/** A subgraph instance shown open on the parent canvas: its inner nodes are read-only children of this frame. */
export const SubgraphFrameNode = memo(({ data, selected, width, height }) => {
  const { node, manifest, severity, onCollapse, onOpen } = data;
  const inputs = manifest?.inputs || [];
  const outputs = manifest?.outputs || [];
  const color = manifest?.ui?.color || '#0f766e';
  const border = severity ? severityColor[severity] : selected ? '#2563eb' : color;
  return (
    <Box
      sx={{
        width,
        height,
        border: 2,
        borderStyle: 'dashed',
        borderColor: border,
        borderRadius: 2,
        bgcolor: 'rgba(15, 118, 110, 0.04)',
        position: 'relative',
      }}
    >
      {inputs.map((p, i) => (
        <Handle key={p.name} id={p.name} type="target" position={Position.Top} style={handleStyle(i, inputs.length)} />
      ))}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.25, py: 0.75 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
          {manifest?.label || node.op}
        </Typography>
        <Typography variant="caption" sx={{ color: 'text.secondary', fontFamily: 'monospace', flex: 1 }}>
          {node.id} · read-only view
        </Typography>
        <Chip size="small" label="Edit" onClick={onOpen} className="nodrag" sx={{ height: 20, fontSize: 11 }} />
        <Chip
          size="small"
          label="Collapse"
          color="primary"
          variant="outlined"
          onClick={onCollapse}
          className="nodrag"
          sx={{ height: 20, fontSize: 11 }}
        />
      </Box>
      {outputs.map((p, i) => (
        <Handle key={p.name} id={p.name} type="source" position={Position.Bottom} style={handleStyle(i, outputs.length)} />
      ))}
    </Box>
  );
});
SubgraphFrameNode.displayName = 'SubgraphFrameNode';
