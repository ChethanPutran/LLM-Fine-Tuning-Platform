// "Export": choose groups, items and options, name the file, and build one signed .mwbundle.
import { useState } from 'react';
import { Alert, Box, Button, TextField, Typography } from '@mui/material';
import { formatBytes } from '../../utils/format';
import { runAction } from '../../utils/plannedAction';
import { startExport } from './api';
import ExportTree from './ExportTree';

const initialChoice = (preview) => ({
  file: preview.file_name,
  groups: Object.fromEntries(preview.groups.map((g) => [g.kind, g.included])),
  items: Object.fromEntries(preview.groups.flatMap((g) => g.items.map((i) => [i.key, { key: i.key, included: i.included, option: i.option ?? null }]))),
});

/** Size with the current choices: included groups, and of those the included items (or the group as a whole). */
const totalOf = (preview, choice) => preview.groups
  .filter((g) => choice.groups[g.kind])
  .reduce((sum, g) => sum + (g.items.length ? g.items.filter((i) => choice.items[i.key].included).reduce((s, i) => s + i.size_bytes, 0) : g.size_bytes), 0);

export default function ExportPanel({ preview, onCancel }) {
  const [choice, setChoice] = useState(() => initialChoice(preview));
  const [message, setMessage] = useState(null);

  const submit = async () => {
    const body = {
      file_name: choice.file,
      groups: Object.keys(choice.groups).filter((k) => choice.groups[k]),
      items: Object.values(choice.items),
    };
    setMessage(await runAction(() => startExport(body), (r) => `Building ${choice.file} (export ${r.export_id}).`));
  };

  return (
    <>
      <Box sx={{ px: 2.5, py: 1.25 }}>
        <ExportTree
          groups={preview.groups} excluded={preview.excluded} choice={choice}
          onGroup={(kind, on) => setChoice({ ...choice, groups: { ...choice.groups, [kind]: on } })}
          onItem={(key, c) => setChoice({ ...choice, items: { ...choice.items, [key]: c } })}
        />
      </Box>
      <Box sx={{ px: 2.5, pb: 1.75, display: 'flex', flexDirection: 'column', gap: 1 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Typography variant="body2">File:</Typography>
          <TextField size="small" variant="standard" value={choice.file} sx={{ flexGrow: 1, '& input': { fontFamily: 'monospace', fontSize: 12 } }}
            slotProps={{ htmlInput: { 'aria-label': 'File name' } }} onChange={(e) => setChoice({ ...choice, file: e.target.value })} />
          <Typography variant="body2" sx={{ fontWeight: 700 }}>Total {formatBytes(totalOf(preview, choice))}</Typography>
        </Box>
        <Typography variant="caption" color="text.secondary">
          One signed file with a SHA-256 hash for every item, so the importer can check nothing was changed.
        </Typography>
        {message && <Alert severity={message.severity} onClose={() => setMessage(null)}>{message.text}</Alert>}
      </Box>
      <Box sx={{ display: 'flex', gap: 1, justifyContent: 'flex-end', px: 2.5, py: 1.5, borderTop: 1, borderColor: 'divider', bgcolor: 'action.hover' }}>
        <Button variant="outlined" onClick={onCancel}>Cancel</Button>
        <Button variant="contained" disabled={!choice.file.trim()} onClick={submit}>Export…</Button>
      </Box>
    </>
  );
}
