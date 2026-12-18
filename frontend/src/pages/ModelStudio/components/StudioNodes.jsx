// Canvas nodes for Model Studio: a library component, a graph input and a graph output (d10 §5), and the edge that
// carries a tensor-shape label. Sizes and colours follow the Studio design (210 x 38 px nodes, 2 px grey edges).
import { memo } from 'react';
import { BaseEdge, EdgeLabelRenderer, Handle, Position, getSmoothStepPath, getStraightPath } from '@xyflow/react';
import { Box, Chip, Typography } from '@mui/material';
import { useTheme } from '@mui/material/styles';
import { MONO_STACK } from '../../../components/Theme';
import { ThreadPin } from './views/CommentsPanel.jsx';

const SEVERITY = { error: 'error.main', warning: 'graph.customBar' };
const BADGE = { error: { bg: 'error.main', t: '!' }, warning: { bg: 'warning.main', t: '▲' } };

/** The round problem badge on a node's top-right corner (Validation design). */
const Badge = ({ severity }) =>
  BADGE[severity] ? (
    <Box
      component="span"
      sx={{
        position: 'absolute', top: -10, right: -10, minWidth: 20, height: 20, px: '5px', boxSizing: 'border-box', borderRadius: '10px',
        bgcolor: BADGE[severity].bg, color: 'common.white', fontSize: 11, fontWeight: 700, display: 'flex', alignItems: 'center',
        justifyContent: 'center', border: 2, borderColor: 'background.paper',
      }}
    >
      {BADGE[severity].t}
    </Box>
  ) : null;
export const NODE_WIDTH = 210;
export const NODE_HEIGHT = 38;

const formatValue = (value) => {
  if (Array.isArray(value)) return value.join('×');
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  return String(value);
};

/** "32 · 3 · stride 2": the node's headline parameters; short names (p, stride, dim) keep their name. */
const paramSummary = (names, params) =>
  names
    .filter((k) => params?.[k] !== undefined)
    .map((k) => (k.length <= 6 ? `${k} ${formatValue(params[k])}` : formatValue(params[k])))
    .join(' · ');

// The first port sits in the middle, so a chain of nodes is a straight line; further ports go to the right.
const handleStyle = (index, count) => ({
  left: index === 0 ? '50%' : `${50 + (40 * index) / Math.max(count - 1, 1)}%`,
  width: 8,
  height: 8,
  minWidth: 0,
  minHeight: 0,
  border: 0,
});

const nodeBox = (selected, severity, io) => ({
  width: NODE_WIDTH,
  height: NODE_HEIGHT,
  boxSizing: 'border-box',
  bgcolor: io ? 'graph.ioNode' : 'background.paper',
  border: selected || severity ? 2 : 1,
  borderColor: severity ? SEVERITY[severity] : selected ? 'primary.main' : 'graph.control',
  borderRadius: '8px',
  display: 'flex',
  alignItems: 'center',
  gap: 1,
  px: selected || severity ? '9px' : '10px',
  fontSize: 12,
  whiteSpace: 'nowrap',
  position: 'relative',
  boxShadow: selected ? '0 0 0 4px rgba(0,122,255,0.18)' : '0 1px 2px rgba(0,0,0,0.06)',
  '& .react-flow__handle': { bgcolor: 'graph.edge', opacity: 0 },
  '&:hover .react-flow__handle, & .react-flow__handle.connectingto, & .react-flow__handle.connectingfrom': { opacity: 1 },
});

export const ComponentNode = memo(({ data, selected }) => {
  const { node, manifest, severity, pin } = data;
  const inputs = manifest?.inputs || [];
  const outputs = manifest?.outputs || [];
  const inline = manifest?.subgraph ? Object.keys(node.params || {}) : manifest?.ui?.inline_params || [];
  const detail = paramSummary(inline, node.params);
  const bold = Boolean(manifest?.subgraph);

  return (
    <Box title={node.id} sx={nodeBox(selected, severity, false)}>
      {inputs.map((p, i) => (
        <Handle key={p.name} id={p.name} type="target" position={Position.Top} style={handleStyle(i, inputs.length)} />
      ))}
      <Box component={bold ? 'b' : 'span'}>{manifest?.label || node.op}</Box>
      {detail && <Box component="span" sx={{ color: 'text.secondary', overflow: 'hidden', textOverflow: 'ellipsis', minWidth: 0 }}>{detail}</Box>}
      <Badge severity={severity} />
      {pin && !severity && (
        <ThreadPin thread={pin} size={22} sx={{ position: 'absolute', top: -11, right: -11, border: 2, borderColor: 'background.paper', boxShadow: '0 1px 3px rgba(0,0,0,0.2)', fontSize: 11 }} />
      )}
      {outputs.map((p, i) => (
        <Handle key={p.name} id={p.name} type="source" position={Position.Bottom} style={handleStyle(i, outputs.length)} />
      ))}
    </Box>
  );
});
ComponentNode.displayName = 'ComponentNode';

const IOBox = ({ name, kind, selected, severity, children }) => (
  <Box sx={nodeBox(selected, severity, true)}>
    {children}
    <Badge severity={severity} />
    <b>{name}</b>
    <Box component="span" sx={{ color: 'text.secondary', overflow: 'hidden', textOverflow: 'ellipsis' }}>{kind}</Box>
  </Box>
);

export const GraphInputNode = memo(({ data, selected }) => {
  const { port, severity } = data;
  return (
    <IOBox name={port.name} kind="input" selected={selected} severity={severity}>
      <Handle id={port.name} type="source" position={Position.Bottom} style={handleStyle(0, 1)} />
    </IOBox>
  );
});
GraphInputNode.displayName = 'GraphInputNode';

export const GraphOutputNode = memo(({ data, selected }) => {
  const { port, severity, role } = data;
  return (
    <IOBox name={port.name} kind={role ? `output → ${role}` : 'output'} selected={selected} severity={severity}>
      <Handle id={port.name} type="target" position={Position.Top} style={handleStyle(0, 1)} />
    </IOBox>
  );
});
GraphOutputNode.displayName = 'GraphOutputNode';

/** An edge with its tensor shape written beside the line (straight when the ends line up, else a rounded step). */
export const ShapeEdge = memo(({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, label, style, markerEnd, selected, data }) => {
  const theme = useTheme();
  const skip = Boolean(data?.skip);
  const error = Boolean(data?.error);
  const straight = Math.abs(sourceX - targetX) < 2;
  // A skip connection between nodes in one column is drawn as a bracket along their right edges (Studio design).
  const bracket = skip && Math.abs(sourceX - targetX) < NODE_WIDTH / 2;
  let path;
  let midX;
  let midY;
  if (bracket) {
    const x = sourceX + NODE_WIDTH / 2;
    const y1 = sourceY - NODE_HEIGHT + 11;
    const y2 = targetY + 9;
    path = `M${x} ${y1} H${x + 11} V${y2} H${x}`;
    midX = x + 20;
    midY = (y1 + y2) / 2;
  } else {
    [path, midX, midY] = straight
      ? getStraightPath({ sourceX, sourceY, targetX, targetY })
      : getSmoothStepPath({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, borderRadius: 8 });
  }
  return (
    <>
      <BaseEdge id={id} path={path} markerEnd={markerEnd} style={{
          stroke: error ? theme.palette.error.main : selected ? theme.palette.primary.main : skip ? theme.palette.graph.skip : theme.palette.graph.edge,
          strokeWidth: 2,
          strokeDasharray: error ? '5 4' : undefined,
          ...style,
        }} />
      {label && (
        <EdgeLabelRenderer>
          <Box
            component="span"
            className="nodrag nopan"
            sx={{
              position: 'absolute', pointerEvents: 'none', fontFamily: skip ? undefined : MONO_STACK, fontSize: 10, whiteSpace: 'nowrap',
              color: error ? 'common.white' : skip ? 'secondary.main' : 'text.secondary',
              ...(error ? { bgcolor: 'error.main', px: '4px', borderRadius: '3px', fontWeight: 600 } : {}),
              transform: bracket
                ? `translate(${midX}px, ${midY - 8}px)`
                : `translate(${sourceX + 10}px, ${sourceY + 3}px)`,
            }}
          >
            {label}
          </Box>
        </EdgeLabelRenderer>
      )}
    </>
  );
});
ShapeEdge.displayName = 'ShapeEdge';

/** A subgraph instance shown open on the parent canvas: its inner nodes are read-only children of this frame. */
export const SubgraphFrameNode = memo(({ data, selected, width, height }) => {
  const { node, manifest, severity, onCollapse, onOpen } = data;
  const inputs = manifest?.inputs || [];
  const outputs = manifest?.outputs || [];
  const color = manifest?.ui?.color || '#0f766e';
  const border = severity ? SEVERITY[severity] : selected ? 'primary.main' : color;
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
