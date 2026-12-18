// The toolbar's bell: the unread count (GET /notifications/counts, refreshed every minute) and the notifications
// popover.
import { useCallback, useEffect, useState } from 'react';
import { Badge, IconButton, Popover, Tooltip } from '@mui/material';
import { NotificationsNone as BellIcon } from '@mui/icons-material';
import { getCounts } from './api';
import NotificationsPanel from './NotificationsPanel.jsx';

const REFRESH_MS = 60_000;

export default function NotificationsButton() {
  const [anchor, setAnchor] = useState(null);
  const [counts, setCounts] = useState(null);

  const refresh = useCallback(() => {
    getCounts().then(setCounts).catch(() => {});
  }, []);

  useEffect(() => {
    const first = setTimeout(refresh, 0);
    const timer = setInterval(refresh, REFRESH_MS);
    return () => { clearTimeout(first); clearInterval(timer); };
  }, [refresh]);

  const unread = counts?.unread || 0;
  return (
    <>
      <Tooltip title="Notifications">
        <IconButton size="small" aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'} onClick={(e) => setAnchor(e.currentTarget)}>
          <Badge badgeContent={unread} color="error" max={99} sx={{ '& .MuiBadge-badge': { fontSize: 10, height: 16, minWidth: 16 } }}>
            <BellIcon fontSize="small" />
          </Badge>
        </IconButton>
      </Tooltip>
      <Popover
        open={Boolean(anchor)}
        anchorEl={anchor}
        onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        slotProps={{ paper: { sx: { mt: 1, borderRadius: '12px', border: 1, borderColor: 'divider', boxShadow: 8 } } }}
      >
        {anchor && <NotificationsPanel counts={counts} onClose={() => setAnchor(null)} onChanged={refresh} />}
      </Popover>
    </>
  );
}
