// One notification: a severity mark (or the author's initials for a mention), title, text and time, and an unread dot.
import { Avatar, Box, ButtonBase, Typography } from '@mui/material';
import { alpha } from '@mui/material/styles';
import { Check, Close, Download, PriorityHigh } from '@mui/icons-material';

// Severity → theme colour and mark (presentation only).
const LOOK = {
  success: { color: 'success', Icon: Check },
  warning: { color: 'warning', Icon: PriorityHigh },
  error: { color: 'error', Icon: Close },
  info: { color: 'info', Icon: Download },
};

const timeText = (iso) => {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const today = new Date();
  return d.toDateString() === today.toDateString()
    ? d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : d.toLocaleDateString([], { weekday: 'short', day: 'numeric', month: 'short' });
};

export default function NotificationItem({ item, onOpen }) {
  const look = LOOK[item.severity] || LOOK.info;
  const { Icon } = look;
  return (
    <ButtonBase
      onClick={() => onOpen(item)}
      sx={{
        width: '100%', display: 'flex', alignItems: 'flex-start', gap: 1.25, px: 1.75, py: 1.1, textAlign: 'left',
        bgcolor: (t) => (item.read ? 'transparent' : alpha(t.palette.primary.main, 0.06)), '&:hover': { bgcolor: 'action.hover' },
      }}
    >
      {item.actor ? (
        <Avatar sx={{ width: 28, height: 28, fontSize: 11, fontWeight: 700, bgcolor: 'secondary.main' }}>{item.actor.initials}</Avatar>
      ) : (
        <Box sx={{
          width: 28, height: 28, flex: '0 0 28px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center',
          bgcolor: (t) => alpha(t.palette[look.color].main, 0.14), color: `${look.color}.main`,
        }}
        >
          <Icon sx={{ fontSize: 15 }} />
        </Box>
      )}
      <Box sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 0.25 }}>
        <Typography sx={{ fontSize: 12, fontWeight: 700, lineHeight: 1.4 }}>{item.title}</Typography>
        <Typography sx={{ fontSize: 12, color: 'text.secondary', lineHeight: 1.4 }}>{item.text}</Typography>
        <Typography variant="caption">{timeText(item.created_at)}</Typography>
      </Box>
      <Box aria-label={item.read ? undefined : 'Unread'} sx={{ width: 8, height: 8, flex: '0 0 8px', mt: 0.5, borderRadius: '50%', bgcolor: item.read ? 'transparent' : 'primary.main' }} />
    </ButtonBase>
  );
}
