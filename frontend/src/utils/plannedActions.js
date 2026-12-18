// Calling an endpoint that may still be planned (d21). A planned endpoint answers with its contract example marked
// as preview data (services/contractPreview.js); a write that gets one did not happen, so the screen says so instead
// of pretending it worked.
import { isPreview } from '../services/contractPreview.js';

export const PLANNED_ACTION = 'Not available yet: the backend for this action is planned.';

/** A readable message for an API error body or Error. */
export const errorText = (err) => {
  if (typeof err?.detail === 'string') return err.detail;
  if (Array.isArray(err?.detail)) return err.detail.map((d) => d.msg || String(d)).join('; ');
  return err?.message || 'Request failed';
};

/**
 * Run a write call. Resolves to { data } for a real answer, { planned: true, message } when the endpoint is planned,
 * or { error } when it failed. Never throws.
 */
export async function runAction(call) {
  try {
    const data = await call();
    if (isPreview(data)) return { planned: true, message: PLANNED_ACTION };
    return { data };
  } catch (err) {
    return { error: errorText(err) };
  }
}

/** An outcome of runAction as an Alert's { severity, text }, or null on success. */
export const outcomeNotice = (outcome) => {
  if (outcome?.planned) return { severity: 'info', text: outcome.message };
  if (outcome?.error) return { severity: 'error', text: outcome.error };
  return null;
};
