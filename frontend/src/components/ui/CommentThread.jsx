// A comment thread: the first comment and its replies (initials avatar, author, time, text) and a reply box.
// `messages`: [{id, author: {name}, text, created_at}]; `onReply(text)` returns a promise (the box clears on success).
import { useState } from 'react';
import { Avatar, Box, Button, TextField, Typography } from '@mui/material';
import { formatTime } from '../../utils/format';

const initials = (name) => String(name || '?').split(/\s+/).map((w) => w[0]).join('').slice(0, 2).toUpperCase();

export default function CommentThread({ messages, onReply, replyPlaceholder = 'Reply…', footer }) {
  const [text, setText] = useState('');
  const [sending, setSending] = useState(false);
  const send = () => {
    if (!text.trim() || !onReply) return;
    setSending(true);
    Promise.resolve(onReply(text.trim()))
      .then((ok) => ok !== false && setText(''))
      .finally(() => setSending(false));
  };
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
      {messages.map((m) => (
        <Box key={m.id} sx={{ display: 'flex', gap: 1 }}>
          <Avatar sx={{ width: 24, height: 24, fontSize: 10, fontWeight: 700, bgcolor: 'primary.main' }}>{initials(m.author?.name)}</Avatar>
          <Box sx={{ minWidth: 0 }}>
            <Typography sx={{ fontSize: 12 }}>
              <b>{m.author?.name || 'Unknown'}</b>{' '}
              <Box component="span" sx={{ color: 'text.secondary' }}>{formatTime(m.created_at)}</Box>
            </Typography>
            <Typography sx={{ fontSize: 12, whiteSpace: 'pre-wrap' }}>{m.text}</Typography>
          </Box>
        </Box>
      ))}
      {onReply && (
        <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.75 }}>
          <TextField size="small" multiline maxRows={4} placeholder={replyPlaceholder} value={text} onChange={(e) => setText(e.target.value)} />
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Box sx={{ flex: 1, minWidth: 0 }}>{footer}</Box>
            <Button size="small" variant="contained" disabled={!text.trim() || sending} onClick={send}>Reply</Button>
          </Box>
        </Box>
      )}
    </Box>
  );
}
