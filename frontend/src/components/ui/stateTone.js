// Tones of model registry, deployment, monitoring and rollout states, for <StatusDot tone>. Presentation only: the
// states come from the API. Unknown states fall back to statusTone.
import { statusTone } from './status';

const SHIP_TONES = {
  production: 'success',
  staging: 'info',
  training: 'warning',
  archived: 'neutral',
  degraded: 'warning',
  starting: 'info',
  open: 'warning',
  resolved: 'success',
  passing: 'success',
  watching: 'warning',
  failing: 'error',
  good: 'success',
  ok: 'success',
  warning: 'warning',
  critical: 'error',
  meets_target: 'success',
  below_target: 'warning',
  rolled_back: 'warning',
  current: 'warning',
  done: 'success',
  passed: 'success',
  not_run: 'neutral',
  supported: 'success',
};

/** The tone of a state (production, degraded, passing, below_target, ...). */
export const stateTone = (status) => SHIP_TONES[String(status || '').toLowerCase()] || statusTone(status);
