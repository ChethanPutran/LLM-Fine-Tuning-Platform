// Team screen calls (d21 "Team"): members, tokens and invites through the /auth routes.
import { apiService } from '../../services/api';

export const loadTeam = async () => {
  const [config, me, users, tokens, invites] = await Promise.all([
    apiService.getAuthConfig(),
    apiService.getMe(),
    apiService.listUsers(),
    apiService.listApiTokens(true),
    apiService.request('/auth/invites'),
  ]);
  return { config, me, users, tokens, invites };
};

export const sendInvite = (body) => apiService.request('/auth/invites', { method: 'POST', data: body });
export const resendInvite = (id) => apiService.request(`/auth/invites/${encodeURIComponent(id)}/resend`, { method: 'POST' });
export const cancelInvite = (id) => apiService.request(`/auth/invites/${encodeURIComponent(id)}`, { method: 'DELETE' });

/** The platform sends no email: the message carries the one-time accept link for the admin to pass on. */
export const inviteText = (lead, invite) => (invite?.accept_url ? `${lead}. Send them this link (shown once): ${invite.accept_url}` : `${lead}.`);
