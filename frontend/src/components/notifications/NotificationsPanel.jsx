// The notifications popover: All / Mentions / Alerts filters with unread counts, today's and earlier notifications,
// mark one read by opening it, mark all as read.
import { useEffect, useState } from 'react';
import { Box, Button, Divider, LinearProgress, Link, Typography } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import PreviewBadge from '../ui/PreviewBadge.jsx';
import Segmented from '../ui/Segmented.jsx';
import { isPreview } from '../../services/contractPreview.js';
import { objectPath } from '../../navigation/objectRoutes';
import { errorText, outcomeNotice, runAction } from '../../utils/plannedActions';
import { listNotifications, markAllRead, markRead } from './api';
import NotificationItem from './NotificationItem.jsx';

const isToday = (iso) => new Date(iso).toDateString() === new Date().toDateString();

export default function NotificationsPanel({ counts, onClose, onChanged }) {
  const navigate = useNavigate();
  const [filter, setFilter] = useState('all');
  const [page, setPage] = useState({ items: [], next: null, loading: true, preview: false, error: null });
  const [notice, setNotice] = useState(null);

  useEffect(() => {
    let cancelled = false;
    listNotifications(filter)
      .then((p) => { if (!cancelled) setPage({ items: p?.items || [], next: p?.next_cursor || null, loading: false, preview: isPreview(p), error: null }); })
      .catch((e) => { if (!cancelled) setPage({ items: [], next: null, loading: false, preview: false, error: errorText(e) }); });
    return () => { cancelled = true; };
  }, [filter]);

  const more = async () => {
    try {
      const p = await listNotifications(filter, page.next);
      setPage((cur) => ({ ...cur, items: [...cur.items, ...(p?.items || [])], next: p?.next_cursor || null }));
    } catch (e) {
      setNotice({ severity: 'error', text: errorText(e) });
    }
  };

  const open = async (item) => {
    if (!item.read) {
      const outcome = await runAction(() => markRead(item.id));
      if (outcome.data) { setPage((cur) => ({ ...cur, items: cur.items.map((n) => (n.id === item.id ? outcome.data : n)) })); onChanged(); }
    }
    const path = objectPath(item.target);
    if (path) { onClose(); navigate(path); }
  };

  const readAll = async () => {
    const outcome = await runAction(() => markAllRead(filter));
    if (outcome.data) { setPage((cur) => ({ ...cur, items: cur.items.map((n) => ({ ...n, read: true })) })); onChanged(); setNotice(null); }
    else setNotice(outcomeNotice(outcome));
  };

  const groups = [
    { label: 'Today', items: page.items.filter((n) => isToday(n.created_at)) },
    { label: 'Earlier', items: page.items.filter((n) => !isToday(n.created_at)) },
  ].filter((g) => g.items.length);
  const withCount = (label, n) => (n ? `${label} ${n}` : label);

  return (
    <Box role="dialog" aria-label="Notifications" sx={{ width: 380, maxWidth: '100vw' }}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, px: 1.75, pt: 1.5, pb: 1.25 }}>
        <Typography sx={{ fontSize: 14, fontWeight: 600, flexGrow: 1 }}>Notifications</Typography>
        <PreviewBadge show={page.preview} />
        <Link component="button" underline="hover" sx={{ fontSize: 12 }} onClick={readAll}>Mark all as read</Link>
      </Box>
      <Box sx={{ px: 1.75, pb: 1.25 }}>
        <Segmented
          ariaLabel="Filter"
          value={filter}
          onChange={setFilter}
          options={[
            { value: 'all', label: 'All' },
            { value: 'mentions', label: withCount('Mentions', counts?.mentions_unread) },
            { value: 'alerts', label: withCount('Alerts', counts?.alerts_unread) },
          ]}
        />
      </Box>
      {notice && <Typography variant="caption" component="div" sx={{ px: 1.75, pb: 1, color: notice.severity === 'error' ? 'error.main' : 'text.secondary' }}>{notice.text}</Typography>}
      {page.loading && <LinearProgress />}
      {page.error && <Typography variant="body2" color="error.main" sx={{ px: 1.75, pb: 1.5 }}>{page.error}</Typography>}
      {!page.loading && !page.error && page.items.length === 0 && (
        <Typography variant="body2" color="text.secondary" sx={{ px: 1.75, pb: 2 }}>Nothing new.</Typography>
      )}
      <Box sx={{ maxHeight: 460, overflowY: 'auto' }}>
        {groups.map((g) => (
          <Box key={g.label}>
            <Divider />
            <Typography variant="overline" component="div" color="text.secondary" sx={{ px: 1.75, pt: 1, pb: 0.5 }}>{g.label}</Typography>
            {g.items.map((n) => <NotificationItem key={n.id} item={n} onOpen={open} />)}
          </Box>
        ))}
      </Box>
      {page.next && (
        <>
          <Divider />
          <Box sx={{ textAlign: 'center', py: 0.75, bgcolor: 'action.hover' }}>
            <Button size="small" onClick={more}>Show more</Button>
          </Box>
        </>
      )}
    </Box>
  );
}
