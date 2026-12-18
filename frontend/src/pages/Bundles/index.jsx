// Project bundle (d21 "Bundle"): export the current project as one signed .mwbundle, or import one after a preview.
import { useState } from 'react';
import { Alert, Box, LinearProgress, Paper, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import SegmentedControl from '../../components/ui/SegmentedControl';
import { isPreview } from '../../services/contractPreview';
import { useApiData } from '../../hooks/useApiData';
import { getExportPreview } from './api';
import ExportPanel from './ExportPanel';
import ImportPanel from './ImportPanel';

const MODES = [{ id: 'export', label: 'Export' }, { id: 'import', label: 'Import' }];

export default function Bundles() {
  const navigate = useNavigate();
  const { data: preview, error, loading } = useApiData(getExportPreview);
  const [mode, setMode] = useState('export');
  const cancel = () => navigate('/overview');

  return (
    <Box sx={{ maxWidth: 680 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(preview)} />
        <SegmentedControl ariaLabel="Export or import" options={MODES} value={mode} onChange={setMode} />
      </ToolbarActions>
      <Paper variant="outlined" sx={{ borderRadius: '14px', overflow: 'hidden' }}>
        <Box sx={{ px: 2.5, pt: 2, pb: 1.5, borderBottom: 1, borderColor: 'divider' }}>
          <Typography sx={{ fontSize: 15, fontWeight: 700 }}>Project bundle</Typography>
          <Typography variant="caption" color="text.secondary">
            Move this project to another machine or share it with a class
          </Typography>
        </Box>
        {loading && <LinearProgress />}
        {error && <Alert severity="error" sx={{ m: 2 }}>Could not load the export preview: {error}</Alert>}
        {preview && mode === 'export' && <ExportPanel preview={preview} onCancel={cancel} />}
        {mode === 'import' && <ImportPanel onCancel={cancel} />}
      </Paper>
    </Box>
  );
}
