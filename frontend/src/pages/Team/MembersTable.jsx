// Workspace members: who, role (editable, except for yourself and single sign-on users), GPU hours this month against
// the quota, and last activity. GPU hours are shown once GET /auth/users reports them (d21 TeamMember).
import { Box, MenuItem, Table, TableBody, TableCell, TableHead, TableRow, TextField, Tooltip, Typography } from '@mui/material';
import InitialsAvatar from '../../components/ui/InitialsAvatar';
import UsageMeter from '../../components/ui/UsageMeter';
import { formatAgo } from '../../utils/relativeTime';

function GpuHours({ user }) {
  const used = user.gpu_hours_month;
  const quota = user.gpu_quota_hours;
  if (used === undefined || used === null) {
    return <Typography variant="caption" color="text.secondary">not reported yet</Typography>;
  }
  if (!quota) return <UsageMeter percent={0} label="no quota" labelWidth={64} tip={`${used} GPU hours, no quota`} />;
  return (
    <UsageMeter percent={(100 * used) / quota} label={`${used} / ${quota} h`} labelWidth={64} tip={`${used} of ${quota} GPU hours used`} />
  );
}

export default function MembersTable({ users, roles, me, onRole }) {
  return (
    <Table size="small" aria-label="Members">
      <TableHead>
        <TableRow>
          <TableCell>Member</TableCell>
          <TableCell>Role</TableCell>
          <TableCell sx={{ width: '28%' }}>GPU hours this month</TableCell>
          <TableCell>Last active</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {users.map((u) => {
          // The bootstrap token (API_TOKENS) acts as the local:admin user.
          const self = u.id === me.user_id || (me.via === 'env-token' && u.subject === 'local:admin');
          const sso = String(u.subject || '').startsWith('oidc:');
          return (
            <TableRow key={u.id} hover sx={{ opacity: u.disabled ? 0.55 : 1 }}>
              <TableCell>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <InitialsAvatar name={u.name} id={u.id} size={26} muted={u.disabled} />
                  <Box sx={{ display: 'flex', flexDirection: 'column', minWidth: 0 }}>
                    <Typography sx={{ fontSize: 13, fontWeight: 600 }} noWrap>{u.name}{u.disabled ? ' (disabled)' : ''}</Typography>
                    <Typography variant="caption" color="text.secondary" noWrap>{u.email || 'no email · API tokens only'}</Typography>
                  </Box>
                </Box>
              </TableCell>
              <TableCell>
                {sso || self ? (
                  <Tooltip title={sso ? 'Set by the identity provider at each sign-in' : 'You cannot change your own role'}>
                    <span>{u.role}</span>
                  </Tooltip>
                ) : (
                  <TextField
                    select size="small" variant="standard" value={u.role} sx={{ minWidth: 110 }}
                    slotProps={{ htmlInput: { 'aria-label': `Role of ${u.name}` } }}
                    onChange={(e) => onRole(u, e.target.value)}
                  >
                    {roles.map((r) => <MenuItem key={r.id} value={r.id}>{r.id}</MenuItem>)}
                  </TextField>
                )}
              </TableCell>
              <TableCell><GpuHours user={u} /></TableCell>
              <TableCell sx={{ color: 'text.secondary' }}>{formatAgo(u.last_seen_at) || '—'}</TableCell>
            </TableRow>
          );
        })}
      </TableBody>
    </Table>
  );
}
