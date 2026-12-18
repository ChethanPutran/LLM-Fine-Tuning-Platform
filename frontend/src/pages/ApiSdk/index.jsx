// API & SDK (d21 "ApiSdk"): drive the current project from the Python SDK, the CLI or plain HTTP. Connection details,
// clients and snippets all come from GET /sdk.
import { useState } from 'react';
import { Alert, Box, Button, LinearProgress, Link, Typography } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import CodeBlock from '../../components/ui/CodeBlock';
import CopyField from '../../components/ui/CopyField';
import SegmentedControl from '../../components/ui/SegmentedControl';
import { isPreview } from '../../services/contractPreview';
import { useApiData } from '../../hooks/useApiData';
import { getSdkInfo } from './api';

export default function ApiSdk() {
  const { data: info, error, loading } = useApiData(getSdkInfo);
  const [tab, setTab] = useState(null);

  if (loading) return <LinearProgress />;
  if (error) return <Alert severity="error">Could not load the API details: {error}</Alert>;

  const clients = info.clients || [];
  const client = clients.find((c) => c.id === tab) || clients[0];

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(info)} />
        <Typography variant="caption" color="text.secondary" noWrap>Drive this project from Python, the terminal or plain HTTP</Typography>
        {clients.length > 1 && (
          <SegmentedControl ariaLabel="Client" options={clients} value={client?.id} onChange={setTab} />
        )}
        <Button variant="outlined" href={info.docs_url || undefined} target="_blank" rel="noreferrer" disabled={!info.docs_url}>
          OpenAPI Docs
        </Button>
      </ToolbarActions>

      <Box sx={{ display: 'grid', gap: 1.25, gridTemplateColumns: { xs: '1fr', md: 'repeat(2, minmax(0, 1fr))' } }}>
        <CopyField label="Project id" value={info.project_id} />
        <CopyField label="Base URL" value={info.base_url} />
      </Box>

      <Alert severity="info">
        You need an API token to log in; the SDK reads it from <code>{info.token_env_var}</code>. Tokens are created and
        revoked in <Link component={RouterLink} to="/team">Team › API tokens</Link>.
        {!info.docs_url && ' Interactive docs are off on this server; the schema is at '}
        {!info.docs_url && <Link href={info.openapi_url} target="_blank" rel="noreferrer">openapi.json</Link>}
      </Alert>

      {client && (
        <>
          <Box sx={{ display: 'flex', alignItems: 'baseline', gap: 1 }}>
            <Typography sx={{ fontSize: 13, fontWeight: 600 }}>{client.label}</Typography>
            <Typography variant="caption" color="text.secondary">
              {[client.package && `${client.package}${client.version ? ` ${client.version}` : ''}`, client.install].filter(Boolean).join(' · ')}
            </Typography>
          </Box>
          <Box sx={{ display: 'grid', gap: 1.75, gridTemplateColumns: { xs: '1fr', md: 'repeat(2, minmax(0, 1fr))' } }}>
            {client.snippets.map((s, i) => (
              <CodeBlock key={s.title} step={i + 1} title={s.title} aside={s.language} code={s.code} />
            ))}
          </Box>
          {client.snippets.length === 0 && (
            <Typography variant="body2" color="text.secondary">No examples for this client yet.</Typography>
          )}
        </>
      )}
    </Box>
  );
}
