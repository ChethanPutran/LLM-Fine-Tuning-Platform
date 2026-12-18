// The WHEN → IF → THEN cards of an automation: its trigger, conditions and actions, each typed by the catalog
// (GET /automations/catalog) and edited with the catalog's field schema.
import { useState } from 'react';
import { Box, Button, IconButton, Menu, MenuItem, Paper, Stack, Tooltip, Typography } from '@mui/material';
import { Add as AddIcon, ArrowForward, CheckCircleOutline, Close as RemoveIcon } from '@mui/icons-material';
import SegmentedControl from '../../components/ui/SegmentedControl.jsx';
import SchemaFields from '../../components/ui/SchemaFields.jsx';
import StepNumber from '../../components/ui/StepNumber.jsx';
import { formatTime } from '../../utils/format';

const Card = ({ heading, children }) => (
  <Paper variant="outlined" sx={{ p: 1.5, borderRadius: '10px', display: 'flex', flexDirection: 'column', gap: 1, minWidth: 0 }}>
    <Typography variant="overline" color="text.secondary">{heading}</Typography>
    {children}
  </Paper>
);

const Arrow = () => (
  <Box sx={{ pt: 11, textAlign: 'center', color: 'text.disabled', display: { xs: 'none', md: 'block' } }}><ArrowForward fontSize="small" /></Box>
);

function AddMenu({ label, specs, onAdd }) {
  const [anchor, setAnchor] = useState(null);
  return (
    <>
      <Button size="small" startIcon={<AddIcon />} onClick={(e) => setAnchor(e.currentTarget)} sx={{ alignSelf: 'flex-start' }}>{label}</Button>
      <Menu anchorEl={anchor} open={Boolean(anchor)} onClose={() => setAnchor(null)}>
        {specs.map((s) => (
          <MenuItem key={s.id} disabled={s.disabled} onClick={() => { setAnchor(null); onAdd(s); }}>{s.label}</MenuItem>
        ))}
      </Menu>
    </>
  );
}

/** One condition or action: its summary (or catalog label); clicking it opens its fields. */
function StepItem({ step, spec, index, numbered, open, onOpen, onChange, onRemove, optionsFor }) {
  // An action is titled by its type and described by its summary; a condition reads as its summary.
  const title = numbered && spec ? spec.label : step.summary || spec?.label || step.type;
  const subtitle = numbered && spec ? step.summary : null;
  return (
    <Paper variant="outlined" sx={{ borderRadius: '7px', overflow: 'hidden' }}>
      <Box onClick={onOpen} sx={{ display: 'flex', gap: 1, alignItems: 'flex-start', p: 1, cursor: 'pointer' }}>
        {numbered ? <StepNumber n={index + 1} size={18} /> : <CheckCircleOutline color="success" sx={{ fontSize: 16 }} />}
        <Box sx={{ flexGrow: 1, minWidth: 0 }}>
          <Typography sx={{ fontSize: 12, fontWeight: numbered ? 600 : 400 }}>{title}</Typography>
          {subtitle && <Typography variant="caption" component="div">{subtitle}</Typography>}
        </Box>
        <Tooltip title="Remove">
          <IconButton size="small" onClick={(e) => { e.stopPropagation(); onRemove(); }} aria-label="Remove"><RemoveIcon sx={{ fontSize: 14 }} /></IconButton>
        </Tooltip>
      </Box>
      {open && !!spec?.fields?.length && (
        <Box sx={{ p: 1, pt: 0.5 }}>
          <SchemaFields fields={spec.fields} values={step.config} optionsFor={optionsFor} onChange={(config) => onChange({ ...step, config })} />
        </Box>
      )}
    </Paper>
  );
}

function StepList({ steps, specs, numbered, addLabel, onChange, optionsFor }) {
  const [openIndex, setOpenIndex] = useState(null);
  const byId = Object.fromEntries(specs.map((s) => [s.id, s]));
  return (
    <>
      {steps.map((step, i) => (
        <StepItem
          key={`${step.type}-${i}`}
          step={step}
          spec={byId[step.type]}
          index={i}
          numbered={numbered}
          open={openIndex === i}
          onOpen={() => setOpenIndex(openIndex === i ? null : i)}
          onChange={(next) => onChange(steps.map((s, j) => (j === i ? next : s)))}
          onRemove={() => onChange(steps.filter((_, j) => j !== i))}
          optionsFor={optionsFor}
        />
      ))}
      <AddMenu label={addLabel} specs={specs} onAdd={(spec) => { onChange([...steps, { type: spec.id, config: {} }]); setOpenIndex(steps.length); }} />
    </>
  );
}

export default function StepCards({ automation, catalog, onChange, optionsFor }) {
  const triggerSpec = catalog.triggers.find((t) => t.id === automation.trigger.type);
  return (
    <Box sx={{ display: 'grid', gap: 0.75, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1fr) 24px minmax(0, 1fr) 24px minmax(0, 1.15fr)' } }}>
      <Card heading="WHEN">
        <SegmentedControl
          ariaLabel="Trigger"
          value={automation.trigger.type}
          options={catalog.triggers.map((t) => ({ id: t.id, label: t.label, disabled: t.disabled }))}
          onChange={(type) => onChange({ ...automation, trigger: { type, config: {} } })}
        />
        {triggerSpec?.description && <Typography variant="caption">{triggerSpec.description}</Typography>}
        <SchemaFields
          fields={triggerSpec?.fields}
          values={automation.trigger.config}
          optionsFor={optionsFor}
          onChange={(config) => onChange({ ...automation, trigger: { ...automation.trigger, config } })}
        />
        {automation.trigger_description && <Typography variant="caption">{automation.trigger_description}</Typography>}
        {!!automation.next_checks?.length && (
          <Stack spacing={0.25}>
            <Typography variant="caption">Next checks</Typography>
            {automation.next_checks.map((t) => <Typography key={t} sx={{ fontSize: 12 }}>{formatTime(t)}</Typography>)}
          </Stack>
        )}
      </Card>
      <Arrow />
      <Card heading="IF">
        <StepList steps={automation.conditions} specs={catalog.conditions} addLabel="Add condition" optionsFor={optionsFor}
                  onChange={(conditions) => onChange({ ...automation, conditions })} />
      </Card>
      <Arrow />
      <Card heading="THEN">
        <StepList numbered steps={automation.actions} specs={catalog.actions} addLabel="Add action" optionsFor={optionsFor}
                  onChange={(actions) => onChange({ ...automation, actions })} />
      </Card>
    </Box>
  );
}
