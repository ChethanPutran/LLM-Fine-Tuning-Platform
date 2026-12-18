// src/components/Navigation.jsx
// The app shell, macOS style: a source-list sidebar (project button, Data / Build / Train / Ship sections, Access and
// Settings at the bottom) and a 52 px toolbar with the screen title. The sections live in navigation/sections.js.
import React, { useState } from 'react';
import {
  AppBar, Toolbar, Typography, Drawer, List, ListItemButton, ListItemIcon, ListItemText, IconButton, Box,
  Tooltip, useTheme, useMediaQuery,
} from '@mui/material';
import {
  Menu as MenuIcon,
  SpaceDashboard as OverviewIcon,
  Settings as SettingsIcon,
  Hub as StudioIcon,
  AccountTree as CanvasIcon,
  Storage as DatasetsIcon,
  VpnKey as AccessIcon,
  PlayArrow as RunsIcon,
  History as HistoryIcon,
  Work as JobsIcon,
  Article as LogsIcon,
  Inventory2 as ArtifactsIcon,
  DarkMode as DarkIcon,
  LightMode as LightIcon,
} from '@mui/icons-material';
import { useNavigate, useLocation } from 'react-router-dom';
import ProjectSwitcher from './ProjectSwitcher';
import { isProjectChosen } from '../services/project.js';
import { FOOTER_ITEMS, SECTIONS, activeItemId, itemHref, pageTitle } from '../navigation/sections.js';
import { ToolbarSlotContext } from './ui';

export const SIDEBAR_WIDTH = 232;
export const TOOLBAR_HEIGHT = 52;

const ICONS = {
  overview: OverviewIcon,
  datasets: DatasetsIcon,
  canvas: CanvasIcon,
  studio: StudioIcon,
  runs: RunsIcon,
  history: HistoryIcon,
  jobs: JobsIcon,
  logs: LogsIcon,
  artifacts: ArtifactsIcon,
  access: AccessIcon,
  settings: SettingsIcon,
};

function SidebarRow({ item, active, onOpen }) {
  const Icon = ICONS[item.icon];
  return (
    <ListItemButton
      selected={active}
      onClick={() => onOpen(item)}
      aria-current={active ? 'page' : undefined}
      sx={{
        height: 28,
        px: 1.25,
        mb: '1px',
        '&.Mui-selected, &.Mui-selected:hover': { bgcolor: 'primary.main', color: 'primary.contrastText' },
      }}
    >
      <ListItemIcon sx={{ minWidth: 26, color: active ? 'inherit' : 'primary.main' }}>
        <Icon sx={{ fontSize: 16 }} />
      </ListItemIcon>
      <ListItemText primary={item.label} slotProps={{ primary: { fontSize: 13, noWrap: true } }} />
    </ListItemButton>
  );
}

const Navigation = ({ children, isDarkMode = false, onToggleTheme }) => {
  const [mobileOpen, setMobileOpen] = useState(false);
  // The element pages render their toolbar actions into (<ToolbarActions>).
  const [toolbarSlot, setToolbarSlot] = useState(null);
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));
  const navigate = useNavigate();
  const location = useLocation();
  const chosen = isProjectChosen();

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
              <SidebarRow key={item.id} item={item} active={item.id === activeId} onOpen={open} />
            ))}
          </List>
        ))
      ) : (
        <Typography sx={{ fontSize: 12, color: 'text.secondary', px: 1.25, pt: 2 }}>
          Open or create a project to start.
        </Typography>
      )}
      <Box sx={{ flexGrow: 1 }} />
      <List dense disablePadding aria-label="Workspace">
        {FOOTER_ITEMS.map((item) => (
          <SidebarRow key={item.id} item={item} active={item.id === activeId} onOpen={open} />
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
          width: { sm: `calc(100% - ${SIDEBAR_WIDTH}px)` },
          ml: { sm: `${SIDEBAR_WIDTH}px` },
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
          <Typography component="h1" sx={{ fontSize: 13, fontWeight: 600, flexGrow: 1 }} noWrap>
            {title}
          </Typography>
          <Box ref={setToolbarSlot} sx={{ display: 'flex', alignItems: 'center', gap: 1 }} />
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

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          p: 3,
          width: { sm: `calc(100% - ${SIDEBAR_WIDTH}px)` },
          ml: { sm: `${SIDEBAR_WIDTH}px` },
          mt: `${TOOLBAR_HEIGHT}px`,
        }}
      >
        <ToolbarSlotContext.Provider value={toolbarSlot}>{children}</ToolbarSlotContext.Provider>
      </Box>
    </>
  );
};

export default Navigation;
