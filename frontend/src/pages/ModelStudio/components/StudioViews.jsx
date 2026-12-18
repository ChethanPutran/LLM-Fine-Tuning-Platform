// The Model Studio sub-screens (d21 "Model Studio"): a row of buttons in the studio header, each opening a view in
// a dialog or a side panel. `ctx` is the studio state the views read (package, report, selection) and its actions.
import { useState } from 'react';
import { Box, Button, Tooltip } from '@mui/material';
import { BarChart, Code, Extension, Inventory2Outlined, ReportProblemOutlined } from '@mui/icons-material';
import ValidationPanel from './views/ValidationPanel.jsx';
import CodeView from './views/CodeView.jsx';
import PackageOverview from './views/PackageOverview.jsx';
import ComponentLibrary from './views/ComponentLibrary.jsx';
import TensorInspector from './views/TensorInspector.jsx';

const VIEWS = [
  { key: 'code', label: 'Code', icon: Code, View: CodeView, tip: 'The graph next to its generated model.py' },
  { key: 'package', label: 'Package', icon: Inventory2Outlined, View: PackageOverview, tip: 'Submodels, their contracts, training data and the training side' },
  { key: 'components', label: 'Components', icon: Extension, View: ComponentLibrary, tip: 'Browse components; write, test and register custom ones' },
  { key: 'inspect', label: 'Inspect', icon: BarChart, View: TensorInspector, needsGraph: true, tip: 'Run one batch and inspect each node\'s tensors' },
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
            <Tooltip key={key} title={disabled ? 'Save the graph first' : tip}>
              <span>
                <Button
                  size="small"
                  startIcon={<Icon fontSize="small" />}
                  disabled={disabled}
                  color={open === key ? 'primary' : 'inherit'}
                  onClick={() => setOpen(open === key ? null : key)}
                >
                  {label}
                </Button>
              </span>
            </Tooltip>
          );
        })}
      </Box>
      {View && <View {...ctx} onClose={() => setOpen(null)} onOpenDefinition={(name) => { setOpen(null); ctx.onOpenDefinition(name); }} />}
    </>
  );
}
