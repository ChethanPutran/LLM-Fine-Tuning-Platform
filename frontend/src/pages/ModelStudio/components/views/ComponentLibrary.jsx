// Component library (d21 "ComponentLibrary"): the catalog by category with search, plus the project's custom
// components and their editor. Data: GET /model-studio/components and /model-studio/custom-components.
import { useState } from 'react';
import { Alert, Box, Button, CircularProgress, InputAdornment, TextField, Typography } from '@mui/material';
import { Add, Search } from '@mui/icons-material';
import ViewFrame from '../../../../components/ui/ViewFrame';
import CountedList from '../../../../components/ui/CountedList';
import CustomComponentForm from './CustomComponentForm.jsx';
import { useLoad } from './viewUtils.js';
import { getComponents, listCustomComponents } from '../../api.js';

const CUSTOM = '$custom'; // the "Custom components" source filter (not a catalog category)

const portsText = (ports) => (ports || []).map((p) => (p.shape ? `${p.name} ${p.shape}` : p.name)).join(', ');
const signatureOf = (c) =>
  c.signature ||
  `${portsText(c.inputs || (c.ports || []).filter((p) => p.direction === 'in'))} → ${portsText(c.outputs || (c.ports || []).filter((p) => p.direction === 'out'))}`;

function ComponentCard({ c, badge, draft, selected, onClick }) {
  return (
    <Box
      onClick={onClick}
      sx={{
        border: draft ? 2 : 1, borderStyle: draft ? 'dashed' : 'solid', borderColor: selected || draft ? 'primary.main' : 'divider',
        borderRadius: '10px', px: 1.5, py: 1.25, display: 'flex', flexDirection: 'column', gap: 0.5, bgcolor: 'background.paper',
        cursor: onClick ? 'pointer' : 'default',
      }}
    >
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75 }}>
        <Typography noWrap sx={{ fontSize: 13, fontWeight: 600, flex: 1 }}>{c.label || c.name}</Typography>
        {badge && <Box component="span" sx={{ fontSize: 10, px: 0.75, borderRadius: '4px', bgcolor: 'action.selected', color: 'text.secondary' }}>{badge}</Box>}
      </Box>
      <Typography sx={{ fontFamily: 'monospace', fontSize: 11, color: 'text.secondary' }}>{signatureOf(c)}</Typography>
      {c.summary && <Typography sx={{ fontSize: 11, color: 'text.secondary', lineHeight: 1.4 }}>{c.summary}</Typography>}
    </Box>
  );
}

export default function ComponentLibrary({ onClose }) {
  const catalog = useLoad(getComponents, 'components');
  const customs = useLoad(listCustomComponents, 'custom');
  const [category, setCategory] = useState(null);
  const [query, setQuery] = useState('');
  const [editing, setEditing] = useState(null); // {component} or {component: null} for a new one
  const [formKey, setFormKey] = useState(0);
  const [planned, setPlanned] = useState(false);

  const categories = catalog.data?.categories || [];
  const components = catalog.data?.components || [];
  const customList = Array.isArray(customs.data) ? customs.data : [];
  const current = category || categories[0]?.id;
  const q = query.trim().toLowerCase();
  const matches = (c) => !q || [c.label, c.name, c.summary].some((t) => String(t || '').toLowerCase().includes(q));
  const shown = current === CUSTOM ? [] : components.filter((c) => c.category === current && matches(c));
  const shownCustom = customList.filter((c) => (current === CUSTOM || c.category === current) && matches(c));
  const currentLabel = current === CUSTOM ? 'Custom components' : categories.find((c) => c.id === current)?.label;
  const rows = [
    ...categories.map((c) => ({
      id: c.id,
      label: c.label,
      count: components.filter((x) => x.category === c.id).length + customList.filter((x) => x.category === c.id).length,
    })),
    ...(categories.length ? [{ id: CUSTOM, label: 'Custom components', count: customList.length }] : []),
  ];

  const open = (component) => {
    setEditing({ component });
    setFormKey((k) => k + 1);
  };
  const saved = (c) => {
    customs.setData([...customList.filter((x) => x.id !== c.id), c]);
    open(c);
  };

  return (
    <ViewFrame onClose={onClose} title="Component library" subtitle="Built-in and custom components of this project" preview={customs.preview || planned}>
      <Box sx={{ width: 220, flexShrink: 0, borderRight: 1, borderColor: 'divider', p: 1, overflowY: 'auto' }}>
        {catalog.loading && <CircularProgress size={16} sx={{ m: 1 }} />}
        <CountedList items={rows} value={current} onChange={setCategory} />
      </Box>

      <Box sx={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}>
        <Box sx={{ height: 52, flexShrink: 0, display: 'flex', alignItems: 'center', gap: 1, px: 2, borderBottom: 1, borderColor: 'divider' }}>
          <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{currentLabel}</Typography>
          <Typography variant="caption" color="text.secondary">{shown.length + shownCustom.length} components</Typography>
          <Box sx={{ flex: 1 }} />
          <TextField
            size="small"
            placeholder="Search components"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            slotProps={{ input: { startAdornment: <InputAdornment position="start"><Search fontSize="small" /></InputAdornment> } }}
            sx={{ width: 220 }}
          />
          <Button size="small" variant="outlined" startIcon={<Add />} onClick={() => open(null)}>New Component</Button>
        </Box>
        <Box sx={{ p: 2, overflowY: 'auto', display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(210px, 1fr))', gap: 1.25, alignContent: 'start' }}>
          {catalog.error && <Alert severity="error">{catalog.error}</Alert>}
          {customs.error && <Alert severity="error">Custom components: {customs.error}</Alert>}
          {shown.map((c) => <ComponentCard key={c.id} c={c} badge={c.source?.replace('_', '-')} />)}
          {shownCustom.map((c) => (
            <ComponentCard key={c.id} c={c} badge={c.status} draft={c.status === 'draft'} selected={editing?.component?.id === c.id} onClick={() => open(c)} />
          ))}
        </Box>
      </Box>

      {editing && (
        <Box sx={{ width: 340, flexShrink: 0, borderLeft: 1, borderColor: 'divider', overflowY: 'auto', bgcolor: 'background.default' }}>
          <Box sx={{ height: 52, display: 'flex', alignItems: 'center', px: 2, borderBottom: 1, borderColor: 'divider' }}>
            <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{editing.component ? editing.component.name : 'New custom component'}</Typography>
          </Box>
          <CustomComponentForm
            key={formKey}
            component={editing.component}
            categories={categories}
            defaultCategory={current === CUSTOM ? categories[0]?.id : current}
            onSaved={saved}
            onDeleted={(id) => {
              customs.setData(customList.filter((x) => x.id !== id));
              setEditing(null);
            }}
            onPreview={() => setPlanned(true)}
          />
        </Box>
      )}
    </ViewFrame>
  );
}
