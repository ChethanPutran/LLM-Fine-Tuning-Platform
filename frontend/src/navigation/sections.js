// The sidebar's sections (Data, Build, Train, Ship, Admin), as in the UI redesign canvas. Only screens that exist are
// listed; a dashboard tab is addressed as /dashboard?tab=<key>, so each one has its own sidebar row and URL.
// Pure data and functions, so it can be tested without React.

export const DASHBOARD_TABS = ['builder', 'runs', 'history', 'jobs', 'logs', 'artifacts'];

export const SECTIONS = [
  {
    label: '',
    items: [{ id: 'overview', label: 'Overview', icon: 'overview', path: '/overview' }],
  },
  {
    label: 'Data',
    items: [
      { id: 'datasets', label: 'Datasets', icon: 'datasets', path: '/datasets' },
      { id: 'data-pipelines', label: 'Data pipelines', icon: 'dataPipelines', path: '/data-pipelines' },
      { id: 'data-sources', label: 'Data sources', icon: 'sources', path: '/data-sources' },
      { id: 'labeling', label: 'Labeling', icon: 'labeling', path: '/labeling' },
    ],
  },
  {
    label: 'Build',
    items: [
      { id: 'builder', label: 'Pipeline Canvas', icon: 'canvas', path: '/dashboard', tab: 'builder' },
      { id: 'studio', label: 'Model Studio', icon: 'studio', path: '/studio/models' },
      { id: 'templates', label: 'Templates', icon: 'templates', path: '/templates' },
      { id: 'automations', label: 'Automations', icon: 'automations', path: '/automations' },
    ],
  },
  {
    label: 'Train',
    items: [
      { id: 'recipes', label: 'Recipes', icon: 'recipes', path: '/recipes' },
      { id: 'sweeps', label: 'Sweeps', icon: 'sweeps', path: '/sweeps' },
      { id: 'runs', label: 'Runs', icon: 'runs', path: '/dashboard', tab: 'runs' },
      { id: 'history', label: 'History', icon: 'history', path: '/dashboard', tab: 'history' },
      { id: 'jobs', label: 'Active Jobs', icon: 'jobs', path: '/dashboard', tab: 'jobs' },
      { id: 'logs', label: 'Logs', icon: 'logs', path: '/dashboard', tab: 'logs' },
      { id: 'lineage', label: 'Lineage', icon: 'lineage', path: '/lineage' },
      { id: 'compare', label: 'Compare', icon: 'compare', path: '/compare' },
      { id: 'federated', label: 'Federated', icon: 'federated', path: '/federated' },
    ],
  },
  {
    label: 'Ship',
    items: [
      { id: 'models', label: 'Models', icon: 'models', path: '/models' },
      { id: 'evaluation', label: 'Evaluation', icon: 'evaluation', path: '/evaluation' },
      { id: 'artifacts', label: 'Artifacts', icon: 'artifacts', path: '/dashboard', tab: 'artifacts' },
      { id: 'deployments', label: 'Deployments', icon: 'deployments', path: '/deployments' },
      { id: 'batch', label: 'Batch inference', icon: 'batch', path: '/batch-inference' },
    ],
  },
  {
    label: 'Admin',
    items: [
      { id: 'compute', label: 'Compute', icon: 'compute', path: '/compute' },
      { id: 'team', label: 'Team', icon: 'team', path: '/team' },
      { id: 'secrets', label: 'Secrets', icon: 'secrets', path: '/secrets' },
      { id: 'plugins', label: 'Plugins', icon: 'plugins', path: '/plugins' },
      { id: 'audit', label: 'Audit log', icon: 'audit', path: '/audit' },
      { id: 'sdk', label: 'API & SDK', icon: 'sdk', path: '/sdk' },
      { id: 'bundles', label: 'Bundles', icon: 'bundles', path: '/bundles' },
      { id: 'classroom', label: 'Classroom', icon: 'classroom', path: '/classroom' },
    ],
  },
];

export const FOOTER_ITEMS = [
  { id: 'access', label: 'Access', icon: 'access', path: '/access' },
  { id: 'settings', label: 'Settings', icon: 'settings', path: '/settings' },
];

const ALL_ITEMS = [...SECTIONS.flatMap((s) => s.items), ...FOOTER_ITEMS];

/** The URL a sidebar item opens. */
export const itemHref = (item) => (item.tab ? `${item.path}?tab=${item.tab}` : item.path);

/** The dashboard tab index named by a query string or URLSearchParams, or -1 when it names none. */
export const tabFromSearch = (search) => DASHBOARD_TABS.indexOf(new URLSearchParams(search || '').get('tab') || '');

/** A copy of `params` (URLSearchParams or a query string) with the dashboard tab set to `index`. */
export function withTab(params, index) {
  const next = new URLSearchParams(params);
  next.set('tab', DASHBOARD_TABS[index] || DASHBOARD_TABS[0]);
  return next;
}

/**
 * The id of the sidebar item for a location. On /dashboard without a tab in the URL, `storedTab` (the tab the
 * dashboard last showed) decides.
 */
export function activeItemId(pathname, search, storedTab = 0) {
  if (pathname === '/dashboard' || pathname.startsWith('/dashboard/')) {
    const index = tabFromSearch(search);
    return DASHBOARD_TABS[index >= 0 ? index : storedTab] || 'builder';
  }
  const detail = detailScreen(pathname);
  if (detail) return detail.item;
  const hit = ALL_ITEMS.find((item) => !item.tab && (pathname === item.path || pathname.startsWith(`${item.path}/`)));
  return hit ? hit.id : null;
}

// Screens reached from another screen rather than the sidebar: their toolbar title and the sidebar row they belong to.
const DETAIL_SCREENS = [
  { pattern: /^\/runs\/[^/]+\/checkpoints\/?$/, title: 'Checkpoints', item: 'runs' },
  { pattern: /^\/runs\/[^/]+\/failure\/?$/, title: 'Failed run', item: 'runs' },
];

const detailScreen = (pathname) => DETAIL_SCREENS.find((d) => d.pattern.test(pathname));

/** The toolbar title for a location: the active item's label, else the app name. */
// Titles of screens that have no sidebar row.
const OTHER_TITLES = { '/projects': 'Projects', '/studio/import': 'Import model', '/new': 'New model', '/welcome': 'Welcome' };

export function pageTitle(pathname, search, storedTab = 0) {
  if (OTHER_TITLES[pathname]) return OTHER_TITLES[pathname];
  if (pathname === '/projects') return 'Projects';
  const detail = detailScreen(pathname);
  if (detail) return detail.title;
  const id = activeItemId(pathname, search, storedTab);
  return ALL_ITEMS.find((item) => item.id === id)?.label || 'Modelwright';
}
