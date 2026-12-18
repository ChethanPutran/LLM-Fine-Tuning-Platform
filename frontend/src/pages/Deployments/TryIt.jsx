// "Try it": send one request to the deployment's model server through the API (which holds the API key) and show
// the response. Images are sent base64-encoded in `images`; tables and text as JSON.
import { useState } from 'react';
import { Alert, Box, Button, MenuItem, TextField, Typography } from '@mui/material';
import { Panel } from '../../components/ui';
import CodeBlock from '../../components/ui/CodeBlock';
import { isPreview } from '../../services/contractPreview';
import { errorText, PLANNED_ACTION_TEXT } from '../../utils/plannedAction';
import { tryDeployment } from './api';

const toBase64 = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(String(reader.result).split(',')[1] || '');
  reader.onerror = () => reject(reader.error);
  reader.readAsDataURL(file);
});

export default function TryIt({ deploymentId, routes, inputKind }) {
  const [route, setRoute] = useState(routes[0] || '');
  const [file, setFile] = useState(null);
  const [json, setJson] = useState('');
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const images = inputKind === 'image_folder';

  const send = async () => {
    setBusy(true);
    try {
      const body = images ? { images: [await toBase64(file)] } : JSON.parse(json || '{}');
      const path = route.split(' ').pop();
      const response = await tryDeployment(deploymentId, { route: path, body });
      setResult(isPreview(response) ? { notice: PLANNED_ACTION_TEXT } : { response });
    } catch (err) {
      setResult({ error: err instanceof SyntaxError ? `The JSON is not valid: ${err.message}` : errorText(err) });
    } finally {
      setBusy(false);
    }
  };

  return (
    <Panel
      title="Try it"
      actions={(
        <TextField select size="small" value={route} onChange={(e) => setRoute(e.target.value)} aria-label="Route"
                   sx={{ minWidth: 150, '& .MuiInputBase-input': { py: 0.5, fontSize: 12 } }}>
          {routes.map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
        </TextField>
      )}
    >
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.25 }}>
        {images ? (
          <Box sx={{ border: 1, borderStyle: 'dashed', borderColor: 'divider', borderRadius: '8px', p: 2, display: 'flex', alignItems: 'center', gap: 1.5 }}>
            <Typography variant="body2" color="text.secondary" sx={{ flexGrow: 1 }} noWrap>
              {file ? file.name : 'Choose an image to send'}
            </Typography>
            <Button size="small" variant="outlined" component="label">
              Choose File…
              <input hidden type="file" accept="image/*" onChange={(e) => setFile(e.target.files?.[0] || null)} />
            </Button>
          </Box>
        ) : (
          <TextField multiline minRows={4} size="small" placeholder='{"rows": [...]}' value={json}
                     onChange={(e) => setJson(e.target.value)} slotProps={{ input: { sx: { fontFamily: 'monospace', fontSize: 12 } } }} />
        )}
        <Button variant="contained" size="small" sx={{ alignSelf: 'flex-start' }} disabled={busy || (images && !file)} onClick={send}>
          Send Request
        </Button>
        {result?.notice && <Alert severity="info">{result.notice}</Alert>}
        {result?.error && <Alert severity="error">{result.error}</Alert>}
        {result?.response && (
          <>
            <CodeBlock title="Response" aside={`${result.response.status_code} · ${Math.round(result.response.elapsed_ms)} ms`}
                       code={typeof result.response.body === 'string' ? result.response.body : JSON.stringify(result.response.body, null, 2)} />
          </>
        )}
      </Box>
    </Panel>
  );
}
