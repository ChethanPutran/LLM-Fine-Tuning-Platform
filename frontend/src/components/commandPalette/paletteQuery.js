// The palette's query language: a leading > searches actions, # runs and @ people (d21 GET /search scope).
// Pure functions, so they can be tested without React.

const PREFIXES = { '>': 'actions', '#': 'runs', '@': 'people' };

/** { q, scope } for what was typed: "#12" → { q: '12', scope: 'runs' }. */
export function parseQuery(text) {
  const raw = String(text || '');
  const scope = PREFIXES[raw.charAt(0)];
  return scope ? { q: raw.slice(1).trim(), scope } : { q: raw.trim(), scope: 'all' };
}

/** Sidebar items whose label matches the query (all of them for an empty query). */
export function matchPages(items, q) {
  const needle = String(q || '').toLowerCase();
  return items.filter((item) => !needle || item.label.toLowerCase().includes(needle));
}
