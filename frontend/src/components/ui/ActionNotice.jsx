// The result of a screen action (usePlannedAction): done, failed, or not available yet because its backend is planned.
import { Alert } from '@mui/material';

export default function ActionNotice({ notice, onClose, sx }) {
  if (!notice) return null;
  return <Alert severity={notice.severity} onClose={onClose} sx={sx}>{notice.text}</Alert>;
}
