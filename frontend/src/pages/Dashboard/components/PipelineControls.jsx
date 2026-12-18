// The pipeline canvas actions, in the window toolbar: auto refresh, import, export, save, clear, and Run.
import { Box, Button, FormControlLabel, IconButton, Switch, Tooltip } from '@mui/material';
import {
  Clear as ClearIcon,
  Download as DownloadIcon,
  PlayArrow as PlayArrowIcon,
  Save as SaveIcon,
  Upload as UploadIcon,
} from '@mui/icons-material';
import { ToolbarActions } from '../../../components/ui';

const Action = ({ title, icon, onClick, disabled, color }) => (
  <Tooltip title={title}>
    <span>
      <IconButton size="small" aria-label={title} onClick={onClick} disabled={disabled} color={color}>{icon}</IconButton>
    </span>
  </Tooltip>
);

export const PipelineControls = ({
  onSave,
  onExport,
  onImport,
  onClear,
  onRun,
  disabled,
  isRunning,
  canRun = true,
  runBlockReason = '',
  autoRefresh,
  setAutoRefresh,
}) => {
  const runDisabled = disabled || isRunning || !canRun;
  return (
    <ToolbarActions>
      {setAutoRefresh && (
        <FormControlLabel
          sx={{ mr: 0.5, '& .MuiFormControlLabel-label': { fontSize: 12 } }}
          control={<Switch size="small" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} />}
          label="Auto refresh"
        />
      )}
      <Action title="Import a pipeline" icon={<UploadIcon fontSize="small" />} onClick={onImport} />
      <Action title="Export as JSON" icon={<DownloadIcon fontSize="small" />} onClick={onExport} disabled={disabled} />
      <Action title="Save pipeline" icon={<SaveIcon fontSize="small" />} onClick={onSave} disabled={disabled} />
      <Action title="Clear all stages" icon={<ClearIcon fontSize="small" />} onClick={onClear}
              disabled={disabled || isRunning} color="error" />
      <Tooltip title={runDisabled && runBlockReason ? runBlockReason : ''}>
        <Box component="span">
          <Button variant="contained" startIcon={<PlayArrowIcon />} onClick={onRun} disabled={runDisabled}>
            {isRunning ? 'Running…' : 'Run'}
          </Button>
        </Box>
      </Tooltip>
    </ToolbarActions>
  );
};
