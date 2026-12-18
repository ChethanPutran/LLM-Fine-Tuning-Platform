// Export a model version to a portable format (d21 "Export"): formats with their status for this model, the chosen
// format's options (from the backend's option schema), the support check, and the export saved as an artifact.
import { useCallback, useState } from 'react';
import { Alert, Box, Button, List, ListItemButton, Paper, TextField, Typography } from '@mui/material';
import { CheckCircleOutline, RemoveCircleOutline, Schedule } from '@mui/icons-material';
import { useNavigate, useParams } from 'react-router-dom';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import PageHeading from '../../components/ui/PageHeading';
import CatalogFieldForm from '../../components/ui/CatalogFieldForm';
import { catalogDefaults } from '../../components/ui/catalogFields';
import { useRequest } from '../../hooks/useRequest';
import { actionNotice, errorText } from '../../utils/plannedAction';
import { formatBytes } from '../../utils/format';
import { keyLabel } from '../../utils/metricFormat';
import { getExportFormats, startExport } from './api';

const STATUS_ICON = { supported: CheckCircleOutline, not_applicable: RemoveCircleOutline, unsupported: RemoveCircleOutline, coming_soon: Schedule };

const statusText = (f) => f.reason || keyLabel(f.status);

function FormatOptions({ format, name, version }) {
  const [values, setValues] = useState(() => catalogDefaults(format.fields || []));
  const [artifactName, setArtifactName] = useState('');
  const [notice, setNotice] = useState(null);
  const navigate = useNavigate();
  const run = async () => {
    try {
      const result = await startExport(name, version, { format: format.id, options: values, artifact_name: artifactName || null });
      setNotice(actionNotice(result, `Export started (job ${result.job_id}); the file is saved to Artifacts.`));
    } catch (err) {
      setNotice({ severity: 'error', text: errorText(err) });
    }
  };
  const check = format.check;
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', flexGrow: 1, minWidth: 0 }}>
      <Box sx={{ p: 2, display: 'flex', flexDirection: 'column', gap: 1.75, flexGrow: 1 }}>
        <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{format.label} options</Typography>
        {format.status !== 'supported' ? (
          <Typography variant="body2" color="text.secondary">{statusText(format)}</Typography>
        ) : (
          <>
            <CatalogFieldForm fields={format.fields || []} values={values} onChange={setValues} />
            {check && (
              <Alert severity={check.supported ? 'success' : 'warning'}>
                {check.message}
                {check.estimated_size_bytes ? ` Estimated file size ${formatBytes(check.estimated_size_bytes)}.` : ''}
                {check.unsupported_components?.length ? ` Unsupported: ${check.unsupported_components.join(', ')}.` : ''}
              </Alert>
            )}
          </>
        )}
        {notice && <Alert severity={notice.severity}>{notice.text}</Alert>}
      </Box>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 2, py: 1.5, borderTop: 1, borderColor: 'divider', bgcolor: 'action.hover' }}>
        <TextField size="small" label="Artifact name" placeholder="default: <model>-v<version>" value={artifactName}
                   onChange={(e) => setArtifactName(e.target.value)} sx={{ flexGrow: 1, maxWidth: 320 }} />
        <Box sx={{ flexGrow: 1 }} />
        <Button onClick={() => navigate(`/models/${encodeURIComponent(name)}?version=${version}`)}>Cancel</Button>
        <Button variant="contained" disabled={format.status !== 'supported' || (check && !check.supported)} onClick={run}>Export</Button>
      </Box>
    </Box>
  );
}

export default function Export() {
  const { modelName, version } = useParams();
  const loader = useCallback(() => getExportFormats(modelName, version), [modelName, version]);
  const { data, error, preview } = useRequest(loader);
  const [chosen, setChosen] = useState(null);
  const formats = data?.formats || [];
  const format = formats.find((f) => f.id === chosen) || formats.find((f) => f.id === data?.default_format) || formats[0];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 900 }}>
      <ToolbarActions><PreviewBadge show={preview} /></ToolbarActions>
      <PageHeading
        title={`Export ${modelName} v${version}`}
        subtitle={data ? `${keyLabel(data.model_kind)} model · ${(data.parameters / 1e6).toFixed(1)} M parameters · input ${data.input_spec}` : ''}
      />
      {error && <Alert severity="error">{error}</Alert>}
      {data && (
        <Paper variant="outlined" sx={{ borderRadius: '12px', overflow: 'hidden', display: 'flex', minHeight: 420 }}>
          <Box sx={{ flex: '0 0 280px', borderRight: 1, borderColor: 'divider', p: 1 }}>
            <Typography variant="caption" component="div" sx={{ px: 1.25, py: 0.75, fontWeight: 600 }}>Format</Typography>
            <List dense disablePadding aria-label="Formats">
              {formats.map((f) => {
                const Icon = STATUS_ICON[f.status] || Schedule;
                const ok = f.status === 'supported';
                return (
                  <ListItemButton key={f.id} selected={f.id === format?.id} onClick={() => setChosen(f.id)}
                                  sx={{ borderRadius: '7px', gap: 1.25, opacity: ok ? 1 : 0.6 }}>
                    <Box sx={{ display: 'flex', flexDirection: 'column', flexGrow: 1 }}>
                      <Typography sx={{ fontSize: 13, fontWeight: f.id === format?.id ? 600 : 400 }}>{f.label}</Typography>
                      <Typography component="span" sx={{ fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 0.5, color: ok ? 'success.main' : 'text.secondary' }}>
                        <Icon sx={{ fontSize: 13 }} />{statusText(f)}
                      </Typography>
                    </Box>
                  </ListItemButton>
                );
              })}
            </List>
          </Box>
          {format && <FormatOptions key={format.id} format={format} name={modelName} version={Number(version)} />}
        </Paper>
      )}
    </Box>
  );
}
