// Shown in the toolbar while a screen displays contract example data (services/contractPreview.js, d21): the
// screen's API is defined but not implemented yet.
import { Chip, Tooltip } from '@mui/material';
import { Science as PreviewIcon } from '@mui/icons-material';

export default function PreviewBadge({ show = true }) {
  if (!show) return null;
  return (
    <Tooltip title="This screen's API is planned but not implemented yet; it shows the example from the API contract.">
      <Chip size="small" color="warning" variant="outlined" icon={<PreviewIcon />} label="Preview data" />
    </Tooltip>
  );
}
