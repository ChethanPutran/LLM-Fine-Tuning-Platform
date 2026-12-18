// One notification: a severity mark (or the author's initials for a mention), title, text and time, and an unread dot.
import { Avatar, Box, ButtonBase, Typography } from '@mui/material';
import { alpha } from '@mui/material/styles';
import { PILL_TINTS } from '../ui/pillTints';
import { formatDay, formatFeedTime } from '../../utils/format';

// Severity → theme colour and mark (presentation only).
const LOOK = {
  success: { color: 'success', mark: '✓' },
  warning: { color: 'warning', mark: '!', bg: 'home.warnTint', fg: 'home.warnText' },
  error: { color: 'error', mark: '✕' },
  info: { color: 'info', mark: '↓', bg: 'background.tint' },
};

// Today's as a clock time ("09:12"), older ones as "Yesterday", a weekday or a date.
const timeText = (iso) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return formatDay(iso) === 'Today'
    ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
    : formatFeedTime(iso);
};

export default function NotificationItem({ item, onOpen }) {
  const look = LOOK[item.severity] || LOOK.info;
  return (
    <ButtonBase
      onClick={() => onOpen(item)}
      sx={{
        width: '100%', font: 'inherit', display: 'flex', alignItems: 'flex-start', gap: 1.25, px: 1.75, py: '9px', textAlign: 'left',
        bgcolor: item.read ? 'transparent' : 'home.unreadTint', '&:hover': { bgcolor: 'action.hover' },
      }}
    >
      {item.actor ? (
        <Avatar sx={{ width: 28, height: 28, fontSize: 12, fontWeight: 700, bgcolor: 'secondary.main', color: 'common.white' }}>{item.actor.initials}</Avatar>
      ) : (
        <Box sx={{
          width: 28, height: 28, flex: '0 0 28px', borderRadius: '50%', fontSize: 12, fontWeight: 700, display: 'flex', alignItems: 'center', justifyContent: 'center',
          bgcolor: look.bg || ((t) => (t.palette.mode === 'light' ? PILL_TINTS[look.color][0] : alpha(t.palette[look.color].main, 0.14))),
          color: look.fg || ((t) => (t.palette.mode === 'light' ? PILL_TINTS[look.color][1] : t.palette[look.color].main)),
        }}
        >
          {look.mark}
        </Box>
      )}
      <Box sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 0.25 }}>
        <Typography sx={{ fontSize: 12, fontWeight: 700, lineHeight: 1.4 }}>{item.title}</Typography>
        <Typography sx={{ fontSize: 12, color: 'text.secondary', lineHeight: 1.4 }}>{item.text}</Typography>
        <Typography variant="caption" sx={{ lineHeight: 1.4 }}>{timeText(item.created_at)}</Typography>
      </Box>
      <Box aria-label={item.read ? undefined : 'Unread'} sx={{ width: 8, height: 8, flex: '0 0 8px', mt: 0.5, borderRadius: '50%', bgcolor: item.read ? 'transparent' : 'primary.main' }} />
    </ButtonBase>
  );
}
