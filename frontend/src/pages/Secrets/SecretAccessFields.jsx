// Who may read a secret: scope (the whole project or a single run) and the stages that may use it. Shared by the
// add form and the edit dialog. Stage options come from GET /pipelines/stages, runs from GET /pipelines/executions.
import { Box, Chip, MenuItem, TextField, Typography } from '@mui/material';
import SegmentedControl from '../../components/ui/SegmentedControl';

const SCOPES = [{ id: 'project', label: 'Project' }, { id: 'run', label: 'Single run' }];

export default function SecretAccessFields({ value, onChange, stages, runs }) {
  const label = (id) => stages.find((s) => s.id === id)?.label || id;
  return (
    <>
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
        <Typography variant="caption" color="text.secondary">Scope</Typography>
        <SegmentedControl
          ariaLabel="Scope" options={SCOPES} value={value.scope} sx={{ alignSelf: 'flex-start' }}
          onChange={(scope) => onChange({ ...value, scope, execution_id: scope === 'run' ? value.execution_id : null })}
        />
      </Box>
      {value.scope === 'run' && (
        <TextField
          select size="small" label="Run" value={value.execution_id || ''}
          onChange={(e) => onChange({ ...value, execution_id: e.target.value })}
        >
          {runs.map((r) => (
            <MenuItem key={r.execution_id} value={r.execution_id}>
              {r.run_number ? `Run #${r.run_number} · ` : ''}{r.pipeline_name || r.execution_id}
            </MenuItem>
          ))}
        </TextField>
      )}
      <TextField
        select size="small" label="Stages that may use it" value={value.stages}
        slotProps={{
          select: {
            multiple: true,
            renderValue: (ids) => (
              <Box sx={{ display: 'flex', gap: 0.5, flexWrap: 'wrap' }}>
                {ids.map((id) => <Chip key={id} size="small" label={label(id)} />)}
              </Box>
            ),
          },
        }}
        onChange={(e) => onChange({ ...value, stages: e.target.value })}
      >
        {stages.map((s) => <MenuItem key={s.id} value={s.id}>{s.label}</MenuItem>)}
      </TextField>
    </>
  );
}
