// Who you are, your API tokens, and (for admins) users and everyone's tokens (ISS-0001, d17 §9).
// Roles and their meaning come from the backend (GET /auth/config, /auth/me).

import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, IconButton,
  MenuItem, Paper, Stack, Switch, Table, TableBody, TableCell, TableHead, TableRow, TextField, Tooltip, Typography,
} from '@mui/material';
import { ContentCopy, DeleteOutline, Logout } from '@mui/icons-material';
import { apiService } from '../../services/api';
import { setToken } from '../../services/auth.js';
import { DEFAULT_PROJECT, getProjectId, setProjectId } from '../../services/project.js';

const errText = (err) => (typeof err?.detail === 'string' ? err.detail : err?.message || 'Request failed');
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString() : '—');
const STATE_COLOR = { active: 'success', expired: 'warning', revoked: 'default' };

function TokenTable({ tokens, users, onRevoke }) {
  const owner = (id) => users?.find((u) => u.id === id)?.name;
  if (!tokens.length) return <Typography color="text.secondary">No tokens yet.</Typography>;
  return (
    <Table size="small">
      <TableHead>
        <TableRow>
          <TableCell>Name</TableCell>
          {users && <TableCell>Owner</TableCell>}
          <TableCell>Starts with</TableCell>
          <TableCell>Role</TableCell>
          <TableCell>State</TableCell>
          <TableCell>Expires</TableCell>
          <TableCell>Last used</TableCell>
          <TableCell />
        </TableRow>
      </TableHead>
      <TableBody>
        {tokens.map((t) => (
          <TableRow key={t.id}>
            <TableCell>{t.name}</TableCell>
            {users && <TableCell>{owner(t.user_id) || t.user_id}</TableCell>}
            <TableCell sx={{ fontFamily: 'monospace' }}>{t.prefix}…</TableCell>
            <TableCell>{t.role}</TableCell>
            <TableCell><Chip size="small" label={t.state} color={STATE_COLOR[t.state]} /></TableCell>
            <TableCell>{t.expires_at ? fmtDate(t.expires_at) : 'never'}</TableCell>
            <TableCell>{fmtDate(t.last_used_at)}</TableCell>
            <TableCell align="right">
              {t.state === 'active' && (
                <Tooltip title="Revoke">
                  <IconButton size="small" aria-label={`Revoke ${t.name}`} onClick={() => onRevoke(t)}>
                    <DeleteOutline fontSize="small" />
                  </IconButton>
                </Tooltip>
              )}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}

function NewTokenDialog({ open, roles, roleHelp, maxRole, users, onClose, onCreated }) {
  const allowed = roles.slice(0, roles.indexOf(maxRole) + 1);
  const [form, setForm] = useState({ name: '', role: '', expires_days: 90, user_id: '' });
  const [error, setError] = useState(null);
  const submit = async () => {
    try {
      const created = await apiService.createApiToken({
        name: form.name.trim(),
        role: form.role || null,
        expires_days: form.expires_days === '' ? null : Number(form.expires_days),
        user_id: form.user_id || null,
      });
      setForm({ name: '', role: '', expires_days: 90, user_id: '' });
      setError(null);
      onCreated(created);
    } catch (err) {
      setError(errText(err));
    }
  };
  return (
    <Dialog open={open} onClose={onClose} maxWidth="xs" fullWidth>
      <DialogTitle>New API token</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ mt: 1 }}>
          {error && <Alert severity="error">{error}</Alert>}
          <TextField label="Name" value={form.name} autoFocus
            onChange={(e) => setForm({ ...form, name: e.target.value })} helperText="Where it is used, e.g. laptop or CI" />
          {users && (
            <TextField select label="For user" value={form.user_id}
              onChange={(e) => setForm({ ...form, user_id: e.target.value })} helperText="Empty: yourself">
              <MenuItem value="">Myself</MenuItem>
              {users.filter((u) => !u.disabled).map((u) => <MenuItem key={u.id} value={u.id}>{u.name} ({u.role})</MenuItem>)}
            </TextField>
          )}
          <TextField select label="Role" value={form.role}
            onChange={(e) => setForm({ ...form, role: e.target.value })} helperText="At most the owner's role">
            <MenuItem value="">Same as the owner</MenuItem>
            {(users ? roles : allowed).map((r) => <MenuItem key={r} value={r}>{r}: {roleHelp[r] || ''}</MenuItem>)}
          </TextField>
          <TextField label="Expires after (days)" type="number" value={form.expires_days}
            onChange={(e) => setForm({ ...form, expires_days: e.target.value })} helperText="Empty: never" />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button variant="contained" onClick={submit} disabled={!form.name.trim()}>Create</Button>
      </DialogActions>
    </Dialog>
  );
}

function Users({ users, roles, me, onChange, onError }) {
  const [draft, setDraft] = useState({ name: '', role: 'viewer' });
  const add = async () => {
    try {
      await apiService.createUser({ name: draft.name.trim(), role: draft.role });
      setDraft({ name: '', role: 'viewer' });
      onChange();
    } catch (err) {
      onError(errText(err));
    }
  };
  const update = async (user, body) => {
    try {
      await apiService.updateUser(user.id, body);
      onChange();
    } catch (err) {
      onError(errText(err));
    }
  };
  return (
    <>
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Name</TableCell>
            <TableCell>Signs in with</TableCell>
            <TableCell>Role</TableCell>
            <TableCell>Last seen</TableCell>
            <TableCell>Enabled</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {users.map((u) => {
            // The bootstrap token (API_TOKENS) acts as the local:admin user.
            const self = u.id === me.user_id || (me.via === 'env-token' && u.subject === 'local:admin');
            const sso = u.subject.startsWith('oidc:');
            return (
              <TableRow key={u.id}>
                <TableCell>{u.name}{u.email ? ` (${u.email})` : ''}</TableCell>
                <TableCell>{sso ? 'single sign-on' : 'API tokens'}</TableCell>
                <TableCell>
                  {sso ? (
                    <Tooltip title="Set by the identity provider at each sign-in"><span>{u.role}</span></Tooltip>
                  ) : (
                    <TextField select size="small" value={u.role} disabled={self} variant="standard"
                      inputProps={{ 'aria-label': `Role of ${u.name}` }}
                      onChange={(e) => update(u, { role: e.target.value })}>
                      {roles.map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
                    </TextField>
                  )}
                </TableCell>
                <TableCell>{fmtDate(u.last_seen_at)}</TableCell>
                <TableCell>
                  <Switch size="small" checked={!u.disabled} disabled={self}
                    inputProps={{ 'aria-label': `Enable ${u.name}` }}
                    onChange={(e) => update(u, { disabled: !e.target.checked })} />
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
      <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
        <TextField size="small" label="New user or service account" value={draft.name}
          onChange={(e) => setDraft({ ...draft, name: e.target.value })} />
        <TextField select size="small" label="Role" value={draft.role} sx={{ minWidth: 140 }}
          onChange={(e) => setDraft({ ...draft, role: e.target.value })}>
          {roles.map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
        </TextField>
        <Button variant="outlined" onClick={add} disabled={!draft.name.trim()}>Add user</Button>
      </Stack>
    </>
  );
}

function Projects({ roles, canCreate, onError }) {
  const current = getProjectId();
  const [projects, setProjects] = useState([]);
  const [members, setMembers] = useState(null);
  const [candidates, setCandidates] = useState([]);
  const [draft, setDraft] = useState('');
  const [adding, setAdding] = useState({ user_id: '', role: 'developer' });

  const load = useCallback(async () => {
    try {
      const list = await apiService.listProjects();
      setProjects(list);
      const mine = list.find((p) => p.id === current);
      if (current !== DEFAULT_PROJECT && mine?.role === 'admin') {
        const [m, c] = await Promise.all([
          apiService.listProjectMembers(current), apiService.listProjectCandidates(current),
        ]);
        setMembers(m);
        setCandidates(c);
      } else {
        setMembers(null);
      }
    } catch (err) {
      onError(errText(err));
    }
  }, [current, onError]);

  useEffect(() => {
    const first = setTimeout(load, 0);
    return () => clearTimeout(first);
  }, [load]);

  const act = (fn) => async () => {
    try {
      await fn();
      load();
    } catch (err) {
      onError(errText(err));
    }
  };
  const create = act(async () => {
    const project = await apiService.createProject({ name: draft.trim() });
    setDraft('');
    setProjectId(project.id);
    window.location.reload();
  });
  const currentName = projects.find((p) => p.id === current)?.name || current;
  const outsiders = candidates.filter((c) => !members?.some((m) => m.user_id === c.id));

  return (
    <Paper sx={{ p: 2, mb: 3 }}>
      <Typography variant="h6" gutterBottom>Projects</Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Runs, model graphs and datasets belong to a project; choose it in the menu. In Default everyone has their
        platform role; in other projects only members, with their project role.
      </Typography>
      <Table size="small" sx={{ mb: 2 }}>
        <TableHead>
          <TableRow><TableCell>Project</TableCell><TableCell>Your role</TableCell><TableCell /></TableRow>
        </TableHead>
        <TableBody>
          {projects.map((p) => (
            <TableRow key={p.id} selected={p.id === current}>
              <TableCell>{p.name}</TableCell>
              <TableCell>{p.role}</TableCell>
              <TableCell align="right">
                {p.id === current ? <Chip size="small" label="current" /> : (
                  <Button size="small" onClick={() => { setProjectId(p.id); window.location.reload(); }}>Open</Button>
                )}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      {canCreate && (
        <Stack direction="row" spacing={1} sx={{ mb: members ? 3 : 0 }}>
          <TextField size="small" label="New project" value={draft} onChange={(e) => setDraft(e.target.value)} />
          <Button variant="outlined" onClick={create} disabled={!draft.trim()}>Create</Button>
        </Stack>
      )}
      {members && (
        <>
          <Stack direction="row" alignItems="center" sx={{ mb: 1 }}>
            <Typography variant="subtitle1" sx={{ flex: 1 }}>Members of {currentName}</Typography>
            <Button size="small" color="error"
              onClick={act(async () => {
                if (!window.confirm(`Delete the project ${currentName}? It must be empty.`)) return;
                await apiService.deleteProject(current);
                setProjectId(DEFAULT_PROJECT);
                window.location.reload();
              })}>
              Delete project
            </Button>
          </Stack>
          <Table size="small">
            <TableBody>
              {members.map((m) => (
                <TableRow key={m.user_id}>
                  <TableCell>{m.name}{m.email ? ` (${m.email})` : ''}</TableCell>
                  <TableCell>
                    <TextField select size="small" variant="standard" value={m.role}
                      inputProps={{ 'aria-label': `Project role of ${m.name}` }}
                      onChange={(e) => act(() => apiService.setProjectMember(current, m.user_id, e.target.value))()}>
                      {roles.map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
                    </TextField>
                  </TableCell>
                  <TableCell align="right">
                    <Tooltip title="Remove from project">
                      <IconButton size="small" aria-label={`Remove ${m.name}`}
                        onClick={act(() => apiService.removeProjectMember(current, m.user_id))}>
                        <DeleteOutline fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
            <TextField select size="small" label="Add user" value={adding.user_id} sx={{ minWidth: 200 }}
              onChange={(e) => setAdding({ ...adding, user_id: e.target.value })}>
              {outsiders.map((c) => <MenuItem key={c.id} value={c.id}>{c.name}</MenuItem>)}
            </TextField>
            <TextField select size="small" label="Role" value={adding.role} sx={{ minWidth: 140 }}
              onChange={(e) => setAdding({ ...adding, role: e.target.value })}>
              {roles.map((r) => <MenuItem key={r} value={r}>{r}</MenuItem>)}
            </TextField>
            <Button variant="outlined" disabled={!adding.user_id}
              onClick={act(async () => {
                await apiService.setProjectMember(current, adding.user_id, adding.role);
                setAdding({ user_id: '', role: 'developer' });
              })}>Add</Button>
          </Stack>
        </>
      )}
    </Paper>
  );
}

export default function Access() {
  const [config, setConfig] = useState(null);
  const [me, setMe] = useState(null);
  const [tokens, setTokens] = useState([]);
  const [users, setUsers] = useState(null);
  const [showAll, setShowAll] = useState(false);
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState(null);
  const [message, setMessage] = useState(null);

  const refresh = useCallback(async () => {
    try {
      const [cfg, who] = await Promise.all([apiService.getAuthConfig(), apiService.getMe()]);
      setConfig(cfg);
      setMe(who);
      const admin = who.role === 'admin';
      setUsers(admin ? await apiService.listUsers() : null);
      setTokens(await apiService.listApiTokens(admin && showAll));
    } catch (err) {
      setMessage({ severity: 'error', text: `Could not load access settings: ${errText(err)}` });
    }
  }, [showAll]);

  useEffect(() => {
    const first = setTimeout(refresh, 0);
    return () => clearTimeout(first);
  }, [refresh]);

  const showError = useCallback((text) => setMessage({ severity: 'error', text }), []);

  const revoke = async (token) => {
    try {
      await apiService.revokeApiToken(token.id);
      refresh();
    } catch (err) {
      setMessage({ severity: 'error', text: errText(err) });
    }
  };

  const signOut = () => {
    setToken('');
    const endSession = config?.oidc?.end_session_endpoint;
    if (me?.via === 'oidc' && endSession) {
      const url = new URL(endSession);
      url.searchParams.set('client_id', config.oidc.client_id);
      url.searchParams.set('post_logout_redirect_uri', window.location.origin);
      window.location.assign(url.toString());
    } else {
      window.location.assign('/');
    }
  };

  if (!me || !config) {
    return <Box sx={{ p: 3 }}>{message ? <Alert severity={message.severity}>{message.text}</Alert> : 'Loading…'}</Box>;
  }
  // Roles and what they allow come from the backend (GET /auth/config).
  const roles = (config.roles || []).map((r) => r.id);
  const roleHelp = Object.fromEntries((config.roles || []).map((r) => [r.id, r.description]));
  const isAdmin = me.role === 'admin';

  return (
    <Box sx={{ p: 3, maxWidth: 1100 }}>
      <Typography variant="h5" gutterBottom>Access</Typography>
      {message && <Alert severity={message.severity} onClose={() => setMessage(null)} sx={{ mb: 2 }}>{message.text}</Alert>}
      {!config.auth_enabled && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          Authentication is off: anyone who can reach the API acts as an admin. Set API_TOKENS or OIDC_ISSUER in
          backend/.env to turn it on; tokens made here start working then.
        </Alert>
      )}

      <Paper sx={{ p: 2, mb: 3 }}>
        <Stack direction="row" alignItems="center" spacing={2}>
          <Box sx={{ flex: 1 }}>
            <Typography variant="subtitle1">{me.name}{me.email ? ` (${me.email})` : ''}</Typography>
            <Typography variant="body2" color="text.secondary">
              Role <b>{me.role}</b> ({roleHelp[me.role] || ''}), signed in with {{
                oidc: 'single sign-on', token: 'an API token', 'env-token': 'the bootstrap token (API_TOKENS)', anonymous: 'no sign-in',
              }[me.via] || me.via}
            </Typography>
          </Box>
          {config.auth_enabled && <Button startIcon={<Logout />} onClick={signOut}>Sign out</Button>}
        </Stack>
      </Paper>

      <Paper sx={{ p: 2, mb: 3 }}>
        <Stack direction="row" alignItems="center" sx={{ mb: 1 }}>
          <Typography variant="h6" sx={{ flex: 1 }}>API tokens</Typography>
          {isAdmin && (
            <FormControlLabel control={<Switch checked={showAll} onChange={(e) => setShowAll(e.target.checked)} />}
              label="Everyone's" />
          )}
          <Button variant="contained" onClick={() => setCreating(true)}>New token</Button>
        </Stack>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
          For scripts, CI and the SDK: send <code>Authorization: Bearer &lt;token&gt;</code>. Only a hash is stored,
          so a token is shown once.
        </Typography>
        <TokenTable tokens={tokens} users={showAll ? users : null} onRevoke={revoke} />
      </Paper>

      <Projects roles={roles} canCreate={me.role !== 'viewer'} onError={showError} />

      {isAdmin && users && (
        <Paper sx={{ p: 2 }}>
          <Typography variant="h6" gutterBottom>Users</Typography>
          <Users users={users} roles={roles} me={me} onChange={refresh} onError={showError} />
        </Paper>
      )}

      <NewTokenDialog open={creating} roles={roles} roleHelp={roleHelp} maxRole={me.role} users={isAdmin ? users : null}
        onClose={() => setCreating(false)}
        onCreated={(token) => { setCreating(false); setCreated(token); refresh(); }} />

      <Dialog open={Boolean(created)} onClose={() => setCreated(null)} maxWidth="sm" fullWidth>
        <DialogTitle>Copy your new token</DialogTitle>
        <DialogContent>
          <Alert severity="info" sx={{ mb: 2 }}>It is shown only now. Store it somewhere safe.</Alert>
          <Stack direction="row" alignItems="center" spacing={1}>
            <TextField fullWidth value={created?.token || ''} inputProps={{ readOnly: true, 'aria-label': 'New token' }}
              sx={{ fontFamily: 'monospace' }} />
            <Tooltip title="Copy">
              <IconButton aria-label="Copy token" onClick={() => navigator.clipboard?.writeText(created?.token || '')}>
                <ContentCopy />
              </IconButton>
            </Tooltip>
          </Stack>
        </DialogContent>
        <DialogActions><Button onClick={() => setCreated(null)}>Done</Button></DialogActions>
      </Dialog>
    </Box>
  );
}
