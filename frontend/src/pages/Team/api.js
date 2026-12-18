// Team screen calls (d21 "Team"): members and tokens through the existing /auth routes, invites are planned.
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
