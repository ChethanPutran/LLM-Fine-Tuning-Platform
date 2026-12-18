// The toolbar's bell: the unread count (GET /notifications/counts, refreshed every minute) and the notifications
// popover.
import { useCallback, useEffect, useState } from 'react';
import { Box, ButtonBase, Popover, Tooltip } from '@mui/material';
import { DesignIcon } from '../ui';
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
        {/* As the Notifications design draws it: a 32 × 28 button, tinted while the panel is open, and a badge. */}
        <ButtonBase
          aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
          onClick={(e) => setAnchor(e.currentTarget)}
          sx={{ position: 'relative', width: 32, height: 28, borderRadius: '6px', bgcolor: anchor ? 'background.accentTint' : 'transparent' }}
        >
          <DesignIcon name="bell" size={17} strokeWidth={1.9} color="primary.main" />
          {unread > 0 && (
            <Box
              component="span"
              sx={{
                position: 'absolute', top: -4, right: -4, minWidth: 16, height: 16, px: '3px', boxSizing: 'border-box',
                borderRadius: '8px', bgcolor: 'error.main', color: 'error.contrastText', fontSize: 10, fontWeight: 700,
                display: 'flex', alignItems: 'center', justifyContent: 'center', border: 2, borderColor: 'background.paper',
              }}
            >
              {unread > 99 ? '99+' : unread}
            </Box>
          )}
        </ButtonBase>
      </Tooltip>
      <Popover
        open={Boolean(anchor)}
        anchorEl={anchor}
        onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        slotProps={{ paper: { sx: { mt: '12px', width: 380, borderRadius: '12px', border: 1, borderColor: 'line.frame', boxShadow: '0 24px 60px rgba(0,0,0,0.22)' } } }}
      >
        {anchor && <NotificationsPanel counts={counts} onClose={() => setAnchor(null)} onChanged={refresh} />}
      </Popover>
    </>
  );
}
