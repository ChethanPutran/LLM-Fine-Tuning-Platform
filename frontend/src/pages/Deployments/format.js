// Display helpers shared by the deployment, monitoring and rollout screens.
import { keyLabel, shortDeploymentId, sinceText } from '../../utils/metricFormat';

const baseName = (uri) => String(uri || '').replace(/\/+$/, '').split('/').pop();

/** "retina-classifier v3", or the model folder's name when the model is not registered. */
export const deploymentTitle = (s) => (s.model_name ? `${s.model_name}${s.model_version ? ` v${s.model_version}` : ''}` : baseName(s.model_uri));

/** "dep-7f3a · Docker on this machine · up 1 day 3 h". */
export function deploymentLine(s, targetLabel) {
  // The server's uptime when given (the same text on every client); otherwise counted from started_at.
  const up = s.status === 'stopped' ? null
    : typeof s.uptime_seconds === 'number' ? `up ${sinceText(new Date(0).toISOString(), s.uptime_seconds * 1000)}`
      : s.started_at ? `up ${sinceText(s.started_at)}` : null;
  return [shortDeploymentId(s.deployment_id), targetLabel || keyLabel(s.target), up].filter(Boolean).join(' · ');
}

/** "Docker · 2 replicas" for the list; a stopped deployment shows only its target ("Kubernetes manifest"). */
export function replicaLine(s) {
  const target = s.target_short_label || keyLabel(s.target);
  if (s.status === 'stopped') return target;
  return `${target} · ${s.replicas_desired} ${s.replicas_desired === 1 ? 'replica' : 'replicas'}`;
}
