// The Model Studio sub-screens (d21 "Model Studio"): a row of buttons in the studio header, each opening a view in
// a dialog or a side panel. `ctx` is the studio state the views read (package, report, selection) and its actions.
import { useState } from 'react';
import { Box, IconButton, Tooltip } from '@mui/material';
import { AutoAwesome, BarChart, ChatBubbleOutline, Code, Difference, Extension, Inventory2Outlined, ReportProblemOutlined } from '@mui/icons-material';
import ValidationPanel from './views/ValidationPanel.jsx';
import CodeView from './views/CodeView.jsx';
import PackageOverview from './views/PackageOverview.jsx';
import ComponentLibrary from './views/ComponentLibrary.jsx';
import TensorInspector from './views/TensorInspector.jsx';
import CommentsPanel from './views/CommentsPanel.jsx';
import GraphDiff from './views/GraphDiff.jsx';
import AssistantPanel from './views/AssistantPanel.jsx';

const VIEWS = [
  { key: 'code', label: 'Code', icon: Code, View: CodeView, tip: 'The graph next to its generated model.py' },
  { key: 'package', label: 'Package', icon: Inventory2Outlined, View: PackageOverview, tip: 'Submodels, their contracts, training data and the training side' },
  { key: 'components', label: 'Components', icon: Extension, View: ComponentLibrary, tip: 'Browse components; write, test and register custom ones' },
  { key: 'inspect', label: 'Inspect', icon: BarChart, View: TensorInspector, needsGraph: true, tip: 'Run one batch and inspect each node\'s tensors' },
  { key: 'comments', label: 'Comments', icon: ChatBubbleOutline, View: CommentsPanel, needsGraph: true, tip: 'Comment threads on nodes and the revision history' },
  { key: 'diff', label: 'Compare revisions', icon: Difference, View: GraphDiff, needsGraph: true, tip: 'Diff two revisions, see size deltas and the runs trained on them' },
  { key: 'assistant', label: 'Assistant', icon: AutoAwesome, View: AssistantPanel, tip: 'Ask about the graph; it proposes changes you approve' },
  { key: 'problems', label: 'Problems', icon: ReportProblemOutlined, View: ValidationPanel, tip: 'Problems grouped by severity, with fixes' },
];

export default function StudioViews({ ctx }) {
  const [open, setOpen] = useState(null);
  const View = VIEWS.find((v) => v.key === open)?.View;
  return (
    <>
      <Box sx={{ display: 'flex', gap: 0.25, flexWrap: 'wrap' }}>
        {VIEWS.map(({ key, label, icon, tip, needsGraph }) => {
          const Icon = icon;
          const disabled = needsGraph && !ctx.graphId;
          return (
            <Tooltip key={key} title={disabled ? `${label}: save the graph first` : `${label}: ${tip}`}>
              <span>
                <IconButton
                  size="small"
                  aria-label={label}
                  aria-pressed={open === key}
                  disabled={disabled}
                  color={open === key ? 'primary' : 'default'}
                  onClick={() => setOpen(open === key ? null : key)}
                  sx={{ borderRadius: '6px', bgcolor: open === key ? 'action.selected' : 'transparent' }}
                >
                  <Icon fontSize="small" />
                </IconButton>
              </span>
            </Tooltip>
          );
        })}
      </Box>
      {View && <View {...ctx} onClose={() => setOpen(null)} onOpenDefinition={(name) => { setOpen(null); ctx.onOpenDefinition(name); }} />}
    </>
  );
}
