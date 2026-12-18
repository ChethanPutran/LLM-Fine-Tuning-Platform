// Settings as a preferences window: a source list of sections on the left, the section's form on the right, and the
// actions (save, reset, import, export, reload) in the shell toolbar. The section is in the URL (?section=ui).
import React, { useState } from 'react';
import {
  Alert, Box, Button, IconButton, LinearProgress, List, Paper, Snackbar, Tooltip,
} from '@mui/material';
import {
  Settings as SettingsIcon, Palette, Speed, Memory, Storage,
  Cloud, Security, Api, DataObject, RestartAlt, Download, Upload, Refresh,
} from '@mui/icons-material';
import { useSearchParams } from 'react-router-dom';
import { SourceListRow, ToolbarActions } from '../../components/ui';

import { useSettings } from './useSettings';
import { ResetDialog } from './components/ResetDialog';
import { ImportDialog } from './components/ImportDialog';

import { GeneralTab } from './tabs/GeneralTab';
import { UITab } from './tabs/UITab';
import { ProcessingTab } from './tabs/ProcessingTab';
import { ModelsTab } from './tabs/ModelsTab';
import { DataTab } from './tabs/DataTab';
import { DeploymentTab } from './tabs/DeploymentTab';
import { SecurityTab } from './tabs/SecurityTab';
import { IntegrationsTab } from './tabs/IntegrationsTab';
import { AdvancedTab } from './tabs/AdvancedTab';

const TABS = [
  { label: 'General',      icon: SettingsIcon, section: 'general' },
  { label: 'Appearance',   icon: Palette,      section: 'ui' },
  { label: 'Processing',   icon: Speed,        section: 'processing' },
  { label: 'Models',       icon: Memory,       section: 'models' },
  { label: 'Data',         icon: Storage,      section: 'data' },
  { label: 'Deployment',   icon: Cloud,        section: 'deployment' },
  { label: 'Security',     icon: Security,     section: 'security' },
  { label: 'Integrations', icon: Api,          section: 'integrations' },
  { label: 'Advanced',     icon: DataObject,   section: 'advanced' },
];

const TAB_COMPONENTS = {
  general: GeneralTab,
  ui: UITab,
  processing: ProcessingTab,
  models: ModelsTab,
  data: DataTab,
  deployment: DeploymentTab,
  security: SecurityTab,
  integrations: IntegrationsTab,
  advanced: AdvancedTab,
};

const Settings = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [resetDialogOpen, setResetDialogOpen] = useState(false);
  const [importDialogOpen, setImportDialogOpen] = useState(false);
  const [pendingImport, setPendingImport] = useState(null);

  const s = useSettings();
  const currentSection = TABS.some((t) => t.section === searchParams.get('section'))
    ? searchParams.get('section') : TABS[0].section;
  const openSection = (section) => setSearchParams((params) => {
    const next = new URLSearchParams(params);
    next.set('section', section);
    return next;
  }, { replace: true });

  /* --------------------------- Handlers --------------------------- */

  const handleChange = (field, value) =>
    s.updateSection(currentSection, field, value);

  const handleImportFile = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        setPendingImport(JSON.parse(e.target.result));
        setImportDialogOpen(true);
      } catch {
        s.setSaveError('Invalid JSON file');
      }
    };
    reader.readAsText(file);
    event.target.value = '';
  };

  const confirmImport = async () => {
    await s.importSettings(pendingImport);
    setPendingImport(null);
    setImportDialogOpen(false);
  };

  const renderActiveTab = () => {
    const Component = TAB_COMPONENTS[currentSection];
    const shared = {
      values: s.settings[currentSection],
      onChange: handleChange,
    };

    if (currentSection === 'data') {
      return (
        <Component
          {...shared}
          locations={s.settings.storage_locations}
          backupList={s.backupList}
          onCreateBackup={s.createBackup}
          onRestoreBackup={(id) => {
            if (
              window.confirm(
                'Restoring a backup will overwrite current settings. Continue?'
              )
            ) {
              s.restoreBackup(id);
            }
          }}
          onDeleteBackup={s.deleteBackup}
        />
      );
    }

    return <Component {...shared} />;
  };

  /* --------------------------- Render --------------------------- */

  // Guard: don't render tabs until the initial settings payload is loaded.
  // Otherwise `s.settings[currentSection]` is undefined and every tab
  // will crash trying to read `values.appName` etc.
  const initialLoading = s.loading && !s.settings;

  return (
    <Box sx={{ maxWidth: 1200 }}>
      <ToolbarActions>
        <Tooltip title="Reload from the server">
          <span><IconButton size="small" onClick={s.loadSettings} disabled={s.loading}><Refresh fontSize="small" /></IconButton></span>
        </Tooltip>
        <Tooltip title="Import from a JSON file">
          <span>
            <IconButton size="small" component="label" disabled={s.loading}>
              <Upload fontSize="small" />
              <input type="file" hidden accept=".json" onChange={handleImportFile} />
            </IconButton>
          </span>
        </Tooltip>
        <Tooltip title="Export as JSON">
          <span><IconButton size="small" onClick={s.exportSettings} disabled={s.loading}><Download fontSize="small" /></IconButton></span>
        </Tooltip>
        <Tooltip title="Reset to defaults">
          <span><IconButton size="small" onClick={() => setResetDialogOpen(true)} disabled={s.loading}><RestartAlt fontSize="small" /></IconButton></span>
        </Tooltip>
        <Button variant="contained" onClick={s.saveSettings} disabled={s.loading}>Save</Button>
      </ToolbarActions>

      {s.saveError && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => s.setSaveError(null)}>{s.saveError}</Alert>
      )}
      {s.loading && <LinearProgress sx={{ mb: 2 }} />}

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: '200px minmax(0, 1fr)' } }}>
        <Paper variant="outlined" sx={{ borderRadius: '10px', p: 0.75 }}>
          <List dense disablePadding aria-label="Settings sections">
            {TABS.map((t) => (
              <SourceListRow key={t.section} icon={t.icon} label={t.label} current="true"
                             active={t.section === currentSection} onClick={() => openSection(t.section)} />
            ))}
          </List>
        </Paper>
        <Box role="region" aria-label={TABS.find((t) => t.section === currentSection).label}>
          {initialLoading ? <LinearProgress /> : renderActiveTab()}
        </Box>
      </Box>

      <ResetDialog
        open={resetDialogOpen}
        onClose={() => setResetDialogOpen(false)}
        onConfirm={async () => {
          await s.resetSettings();
          setResetDialogOpen(false);
        }}
      />

      <ImportDialog
        open={importDialogOpen}
        onClose={() => setImportDialogOpen(false)}
        onConfirm={confirmImport}
      />

      {/* Success toast only. Error is shown inline above. */}
      <Snackbar
        open={s.saveSuccess}
        autoHideDuration={3000}
        onClose={s.clearSaveSuccess}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert severity="success" onClose={s.clearSaveSuccess}>
          Settings saved successfully!
        </Alert>
      </Snackbar>
    </Box>
  );
};

export default Settings;