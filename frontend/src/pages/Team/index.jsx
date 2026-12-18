// Team (d21 "Team"): workspace members and their roles, pending invites and API tokens. Members and tokens use the
// existing /auth routes (the same pieces as Access); invites are planned.
import { useState } from 'react';
import { Alert, Box, Button, LinearProgress, Typography } from '@mui/material';
import { Panel, PreviewBadge, StatusDot, ToolbarActions } from '../../components/ui';
import { isPreview } from '../../services/contractPreview';
import { apiService } from '../../services/api';
import { useApiData } from '../../hooks/useApiData';
import { runAction } from '../../utils/plannedAction';
import { formatAgo } from '../../utils/relativeTime';
import { NewTokenDialog, NewTokenShown, TokenTable } from '../Access/tokens';
import { cancelInvite, loadTeam, resendInvite, sendInvite } from './api';
import InviteDialog from './InviteDialog';
import MembersTable from './MembersTable';

const small = { minWidth: 0, py: 0, px: 1, fontSize: 11 };

export default function Team() {
  const { data, error, loading, reload } = useApiData(loadTeam);
  const [message, setMessage] = useState(null);
  const [inviting, setInviting] = useState(false);
  const [creatingToken, setCreatingToken] = useState(false);
  const [createdToken, setCreatedToken] = useState(null);

  const act = async (action, doneText) => {
    const result = await runAction(action, doneText);
    setMessage(result);
    if (result.severity === 'success') reload();
  };

  if (loading) return <LinearProgress />;
  if (error) return <Alert severity="error">Could not load the team: {error}</Alert>;

  const { config, me, users, tokens, invites } = data;
  const roles = config.roles || [];
  const pending = invites.filter((i) => i.status === 'pending');

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(invites)} />
        <Typography variant="caption" color="text.secondary" noWrap>
          {users.length} {users.length === 1 ? 'member' : 'members'} · {pending.length} pending {pending.length === 1 ? 'invite' : 'invites'}
        </Typography>
        <StatusDot
          status={config.oidc?.enabled ? 'healthy' : 'pending'}
          label={config.oidc?.enabled ? 'Single sign-on via OIDC · connected' : 'Single sign-on off'}
        />
        <Button variant="contained" onClick={() => setInviting(true)}>Invite…</Button>
      </ToolbarActions>

      {message && <Alert severity={message.severity} onClose={() => setMessage(null)}>{message.text}</Alert>}
      {!config.auth_enabled && (
        <Alert severity="warning">
          Authentication is off: anyone who can reach the API acts as an admin. Roles and tokens take effect once it is on.
        </Alert>
      )}

      <Panel title="Members" bodySx={{ px: 0, pb: 0.5 }}>
        <MembersTable
          users={users} roles={roles} me={me}
          onRole={(u, role) => act(() => apiService.updateUser(u.id, { role }), `${u.name} is now ${role}.`)}
        />
      </Panel>

      <Box sx={{ display: 'grid', gap: 2, alignItems: 'start', gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 0.8fr) minmax(0, 1.2fr)' } }}>
        <Panel title="Pending invites">
          {pending.length === 0 && <Typography variant="body2" color="text.secondary">No pending invites.</Typography>}
          {pending.map((v) => (
            <Box key={v.id} sx={{ display: 'flex', alignItems: 'center', gap: 1, py: 0.75 }}>
              <Box sx={{ display: 'flex', flexDirection: 'column', flexGrow: 1, minWidth: 0 }}>
                <Typography sx={{ fontSize: 13 }} noWrap>{v.email}</Typography>
                <Typography variant="caption" color="text.secondary">{v.role} · sent {formatAgo(v.sent_at)} by {v.invited_by?.name}</Typography>
              </Box>
              <Button size="small" variant="outlined" sx={small} onClick={() => act(() => resendInvite(v.id), `Invite to ${v.email} sent again.`)}>Resend</Button>
              <Button size="small" variant="outlined" color="error" sx={small} onClick={() => act(() => cancelInvite(v.id), `Invite to ${v.email} cancelled.`)}>Cancel</Button>
            </Box>
          ))}
          <Box sx={{ mt: 1, p: 1.25, borderRadius: 2, bgcolor: 'action.hover', fontSize: 12, color: 'text.secondary', lineHeight: 1.5 }}>
            {roles.map((r) => <div key={r.id}><b>{r.id}</b>: {r.description}</div>)}
          </Box>
        </Panel>

        <Panel
          title="API tokens"
          actions={<Button size="small" variant="outlined" onClick={() => setCreatingToken(true)}>New Token…</Button>}
          bodySx={{ px: 0, pb: 1 }}
        >
          <Box sx={{ px: tokens.length ? 0 : 2 }}>
            <TokenTable tokens={tokens} users={users} onRevoke={(t) => act(() => apiService.revokeApiToken(t.id), `${t.name} revoked.`)} />
          </Box>
          <Typography variant="caption" color="text.secondary" component="div" sx={{ px: 2, pt: 1 }}>
            A token is shown once, when it is created. Only its hash is stored.
          </Typography>
        </Panel>
      </Box>

      <InviteDialog
        open={inviting} roles={roles} onClose={() => setInviting(false)}
        onSend={(body) => { setInviting(false); act(() => sendInvite(body), `Invite sent to ${body.email}.`); }}
      />
      <NewTokenDialog
        open={creatingToken} roles={roles.map((r) => r.id)} roleHelp={Object.fromEntries(roles.map((r) => [r.id, r.description]))}
        maxRole={me.role} users={users} onClose={() => setCreatingToken(false)}
        onCreated={(token) => { setCreatingToken(false); setCreatedToken(token); reload(); }}
      />
      <NewTokenShown token={createdToken} onClose={() => setCreatedToken(null)} />
    </Box>
  );
}
