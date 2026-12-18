// "Invite…": an email address and a role (roles from GET /auth/config).
import { useState } from 'react';
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, TextField } from '@mui/material';

export default function InviteDialog({ open, roles, onClose, onSend }) {
  const [form, setForm] = useState({ email: '', role: roles[0]?.id || '' });
  const send = () => {
    onSend({ email: form.email.trim(), role: form.role || roles[0]?.id });
    setForm({ email: '', role: roles[0]?.id || '' });
  };
  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Invite someone</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <TextField label="Email" type="email" autoFocus value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
          <TextField select label="Role" value={form.role || roles[0]?.id || ''} onChange={(e) => setForm({ ...form, role: e.target.value })}>
            {roles.map((r) => <MenuItem key={r.id} value={r.id}>{r.id}: {r.description}</MenuItem>)}
          </TextField>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={send} disabled={!form.email.includes('@')}>Send invite</Button>
      </DialogActions>
    </Dialog>
  );
}
