// src/components/Navigation.jsx
// The app shell, macOS style: a source-list sidebar (project button, Data / Build / Train / Ship / Admin sections, Access and
// Settings at the bottom) and a 52 px toolbar with the screen title. The sections live in navigation/sections.js.
import React, { useCallback, useMemo, useState } from 'react';
import {
  AppBar, Toolbar, Typography, Drawer, List, IconButton, Box,
  Tooltip, useTheme, useMediaQuery,
} from '@mui/material';
import {
  Menu as MenuIcon,
  SpaceDashboardOutlined as OverviewIcon,
  SettingsOutlined as SettingsIcon,
  HubOutlined as StudioIcon,
  AccountTreeOutlined as CanvasIcon,
  StorageOutlined as DatasetsIcon,
  VpnKeyOutlined as AccessIcon,
  PlayArrowOutlined as RunsIcon,
  HistoryOutlined as HistoryIcon,
  WorkOutlined as JobsIcon,
  ArticleOutlined as LogsIcon,
  Inventory2Outlined as ArtifactsIcon,
  DnsOutlined as ComputeIcon,
  GroupOutlined as TeamIcon,
  KeyOutlined as SecretsIcon,
  ExtensionOutlined as PluginsIcon,
  ReceiptLongOutlined as AuditIcon,
  CodeOutlined as SdkIcon,
  ArchiveOutlined as BundlesIcon,
  SchoolOutlined as ClassroomIcon,
  ViewQuiltOutlined as TemplatesIcon,
  BoltOutlined as AutomationsIcon,
  TransformOutlined as DataPipelinesIcon,
  ModelTrainingOutlined as ModelsIcon,
  AssessmentOutlined as EvaluationIcon,
  RocketLaunchOutlined as DeploymentsIcon,
  DynamicFeedOutlined as BatchIcon,
  TravelExploreOutlined as SourcesIcon,
  LabelOutlined as LabelingIcon,
  TuneOutlined as RecipesIcon,
  ScatterPlotOutlined as SweepsIcon,
  TimelineOutlined as LineageIcon,
  CompareArrowsOutlined as CompareIcon,
  HiveOutlined as FederatedIcon,
  DarkMode as DarkIcon,
  LightMode as LightIcon,
} from '@mui/icons-material';
import { useNavigate, useLocation } from 'react-router-dom';
import ProjectSwitcher from './ProjectSwitcher';
import NotificationsButton from './notifications/NotificationsButton.jsx';
import CommandPalette from './commandPalette/CommandPalette.jsx';
import { isProjectChosen } from '../services/project.js';
import { FOOTER_ITEMS, SECTIONS, activeItemId, itemHref, pageTitle } from '../navigation/sections.js';
import { PageChromeContext, SourceListRow, ToolbarSlotContext } from './ui';
import { apiService } from '../services/api.jsx';
import { useApiData } from '../hooks/useApiData.js';

export const SIDEBAR_WIDTH = 232;
export const TOOLBAR_HEIGHT = 52;

const ICONS = {
  overview: OverviewIcon,
  datasets: DatasetsIcon,
  dataPipelines: DataPipelinesIcon,
  sources: SourcesIcon,
  labeling: LabelingIcon,
  recipes: RecipesIcon,
  sweeps: SweepsIcon,
  lineage: LineageIcon,
  compare: CompareIcon,
  federated: FederatedIcon,
  canvas: CanvasIcon,
  studio: StudioIcon,
  templates: TemplatesIcon,
  automations: AutomationsIcon,
  runs: RunsIcon,
  history: HistoryIcon,
  jobs: JobsIcon,
  logs: LogsIcon,
  artifacts: ArtifactsIcon,
  compute: ComputeIcon,
  team: TeamIcon,
  secrets: SecretsIcon,
  plugins: PluginsIcon,
  audit: AuditIcon,
  sdk: SdkIcon,
  bundles: BundlesIcon,
  classroom: ClassroomIcon,
  models: ModelsIcon,
  evaluation: EvaluationIcon,
  deployments: DeploymentsIcon,
  batch: BatchIcon,
  access: AccessIcon,
  settings: SettingsIcon,
};

// Colour of the workspace status dot, by tone.
const TONE_DOT = { success: 'success.main', warning: 'warning.main', error: 'error.main', neutral: 'text.disabled' };

const Navigation = ({ children, isDarkMode = false, onToggleTheme }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  // The element pages render their toolbar actions into (<ToolbarActions>).
  const [toolbarSlot, setToolbarSlot] = useState(null);
  // A screen's own heading (<PageHeading>) and list pane (<ListPane>, its width), in place of the plain title.
  const [heading, setHeading] = useState(null);
  const [listSlot, setListSlot] = useState(null);
  const [listWidth, setListWidth] = useState(0);
  const chrome = useMemo(() => ({ setHeading, listSlot, setListWidth }), [listSlot]);
  const contentLeft = SIDEBAR_WIDTH + listWidth;
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));
  const navigate = useNavigate();
  const location = useLocation();
  const chosen = isProjectChosen();
  // Item counts and the status line under the sections (GET /workspace/sidebar).
  const loadSummary = useCallback(() => apiService.getSidebarSummary(), []);
  const summary = useApiData(chosen ? loadSummary : null).data;
  const counts = summary?.counts || {};

  // Until a project is opened every route shows the projects page (ISS-0057).
  const activeId = chosen ? activeItemId(location.pathname, location.search) : null;
  const title = chosen ? pageTitle(location.pathname, location.search) : 'Projects';

  const open = (item) => {
    navigate(itemHref(item));
    if (isMobile) setMobileOpen(false);
  };

  const sidebar = (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100%', px: 1.25, py: 1.5, boxSizing: 'border-box' }}>
      <ProjectSwitcher onNavigate={() => isMobile && setMobileOpen(false)} />
      {chosen ? (
        SECTIONS.map((section) => (
          <List
            key={section.label || 'project'}
            dense
            disablePadding
            component="nav"
            aria-label={section.label || 'Project'}
            sx={{ pt: section.label ? 0 : 0.75 }}
          >
            {section.label && (
              <Typography
                component="div"
                sx={{ fontSize: 11, fontWeight: 600, color: 'text.secondary', px: 1.25, pt: 1.25, pb: 0.5 }}
              >
                {section.label}
              </Typography>
            )}
            {section.items.map((item) => (
              <SourceListRow
                key={item.id}
                icon={ICONS[item.icon]}
                label={item.label}
                count={counts[item.id]}
                active={item.id === activeId}
                onClick={() => open(item)}
              />
            ))}
          </List>
        ))
      ) : (
        <Typography sx={{ fontSize: 12, color: 'text.secondary', px: 1.25, pt: 2 }}>
          Open or create a project to start.
        </Typography>
      )}
      <Box sx={{ flexGrow: 1 }} />
      {summary?.status && (
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.75, px: 1.25, pb: 1 }}>
          <Box
            sx={{ width: 7, height: 7, borderRadius: '50%', flexShrink: 0, bgcolor: TONE_DOT[summary.status.tone] || 'text.disabled' }}
          />
          <Typography noWrap sx={{ fontSize: 11, color: 'text.secondary' }}>
            {summary.status.label}
          </Typography>
        </Box>
      )}
      <List dense disablePadding aria-label="Workspace">
        {FOOTER_ITEMS.map((item) => (
          <SourceListRow key={item.id} icon={ICONS[item.icon]} label={item.label} active={item.id === activeId} onClick={() => open(item)} />
        ))}
      </List>
    </Box>
  );

  const drawerPaper = { boxSizing: 'border-box', width: SIDEBAR_WIDTH };

  return (
    <>
      <AppBar
        position="fixed"
        sx={{
          width: { sm: `calc(100% - ${contentLeft}px)` },
          ml: { sm: `${contentLeft}px` },
          zIndex: theme.zIndex.drawer + 1,
        }}
      >
        <Toolbar variant="dense" sx={{ minHeight: `${TOOLBAR_HEIGHT}px !important`, gap: 1 }}>
          <IconButton
            color="inherit"
            aria-label="open sidebar"
            edge="start"
            onClick={() => setMobileOpen((v) => !v)}
            sx={{ display: { sm: 'none' } }}
          >
            <MenuIcon />
          </IconButton>
          <Box sx={{ display: 'flex', flexDirection: 'column', flexGrow: 1, minWidth: 0 }}>
            <Typography component="h1" sx={{ fontSize: 13, fontWeight: 600 }} noWrap>
              {heading?.title || title}
            </Typography>
            {heading?.subtitle && (
              <Typography component="div" sx={{ fontSize: 11, color: 'text.secondary' }} noWrap>{heading.subtitle}</Typography>
            )}
          </Box>
          <Box ref={setToolbarSlot} sx={{ display: 'flex', alignItems: 'center', gap: 1 }} />
          {chosen && <NotificationsButton />}
          {chosen && <CommandPalette />}
          {onToggleTheme && (
            <Tooltip title={isDarkMode ? 'Light appearance' : 'Dark appearance'}>
              <IconButton size="small" onClick={onToggleTheme} aria-label="Toggle appearance">
                {isDarkMode ? <LightIcon fontSize="small" /> : <DarkIcon fontSize="small" />}
              </IconButton>
            </Tooltip>
          )}
        </Toolbar>
      </AppBar>

      <Box component="nav" sx={{ width: { sm: SIDEBAR_WIDTH }, flexShrink: { sm: 0 } }} aria-label="Sidebar">
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          ModalProps={{ keepMounted: true }}
          sx={{ display: { xs: 'block', sm: 'none' }, '& .MuiDrawer-paper': drawerPaper }}
        >
          {sidebar}
        </Drawer>
        <Drawer
          variant="permanent"
          open
          sx={{ display: { xs: 'none', sm: 'block' }, '& .MuiDrawer-paper': drawerPaper }}
        >
          {sidebar}
        </Drawer>
      </Box>

      {/* The list pane of a list-and-detail screen; empty (0 px) on other screens. */}
      <Box
        ref={setListSlot}
        aria-label="List"
        sx={{
          display: listWidth ? 'block' : 'none',
          position: { xs: 'static', sm: 'fixed' },
          top: 0,
          bottom: 0,
          left: { sm: SIDEBAR_WIDTH },
          width: { xs: '100%', sm: listWidth },
          mt: { xs: `${TOOLBAR_HEIGHT}px`, sm: 0 },
          maxHeight: { xs: 320, sm: 'none' },
          bgcolor: 'background.listPane',
          borderRight: 1,
          borderColor: 'divider',
          boxSizing: 'border-box',
        }}
      />

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          px: '20px',
          py: '18px',
          minHeight: `calc(100vh - ${TOOLBAR_HEIGHT}px)`,
          boxSizing: 'border-box',
          bgcolor: 'background.paper',
          width: { sm: `calc(100% - ${contentLeft}px)` },
          ml: { sm: `${contentLeft}px` },
          mt: { xs: listWidth ? 0 : `${TOOLBAR_HEIGHT}px`, sm: `${TOOLBAR_HEIGHT}px` },
        }}
      >
        <PageChromeContext.Provider value={chrome}>
          <ToolbarSlotContext.Provider value={toolbarSlot}>{children}</ToolbarSlotContext.Provider>
        </PageChromeContext.Provider>
      </Box>
    </>
  );
};

export default Navigation;
