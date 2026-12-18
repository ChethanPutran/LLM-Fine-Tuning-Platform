// Display helpers shared by the deployment, monitoring and rollout screens.
import { keyLabel, shortDeploymentId, sinceText } from '../../utils/metricFormat';

const baseName = (uri) => String(uri || '').replace(/\/+$/, '').split('/').pop();

/** "retina-classifier v3", or the model folder's name when the model is not registered. */
export const deploymentTitle = (s) => (s.model_name ? `${s.model_name}${s.model_version ? ` v${s.model_version}` : ''}` : baseName(s.model_uri));

/** "dep-7f3a · Docker on this machine · up 1 day 3 h". */
export function deploymentLine(s, targetLabel) {
  const up = s.status !== 'stopped' && s.started_at ? `up ${sinceText(s.started_at)}` : null;
  return [shortDeploymentId(s.deployment_id), targetLabel || keyLabel(s.target), up].filter(Boolean).join(' · ');
}

/** "Docker · 2 replicas" for the list. */
export const replicaLine = (s) => `${keyLabel(s.target)} · ${s.replicas_desired} ${s.replicas_desired === 1 ? 'replica' : 'replicas'}`;
