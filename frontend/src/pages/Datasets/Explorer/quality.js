// A dataset quality check as a CheckList row: '41 · Review'.
const RESULT = { good: 'Good', review: 'Review', failed: 'Failed', computing: 'Computing', skipped: 'Skipped' };

export const checkRows = (checks, withAction = false) => checks.map((c) => ({
  id: c.id,
  status: c.status,
  title: c.title,
  detail: c.method,
  result: c.count != null ? `${c.count.toLocaleString()} · ${RESULT[c.status] || c.status}` : RESULT[c.status] || c.status,
  action: withAction && c.has_items ? 'Show items' : null,
}));
