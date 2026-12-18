// "Publish Bundle…": make a finished export (from the Bundles screen) available to the students.
import { useState } from 'react';
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, Link, Stack, TextField } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';

export default function PublishDialog({ open, onClose, onPublish }) {
  const [form, setForm] = useState({ export_id: '', title: '' });
  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle>Publish a bundle</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          <TextField label="Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          <TextField
            label="Export id" value={form.export_id} onChange={(e) => setForm({ ...form, export_id: e.target.value })}
            helperText={<>A finished export; build one on the <Link component={RouterLink} to="/bundles">Bundles</Link> screen.</>}
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" disabled={!form.export_id.trim() || !form.title.trim()} onClick={() => onPublish(form)}>Publish</Button>
      </DialogActions>
    </Dialog>
  );
}
