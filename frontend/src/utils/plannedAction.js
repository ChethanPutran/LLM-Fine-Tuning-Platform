// Actions on screens whose backend is planned (d21): a planned endpoint answers with its contract example, so the
// action did nothing. Say so instead of pretending it worked.
import { isPreview } from '../services/contractPreview';

export const PLANNED_ACTION_TEXT = 'Not available yet: the backend for this action is planned.';

/** Readable text of an API error (FastAPI detail, or the message). */
export const errorText = (err) => {
  if (typeof err?.detail === 'string') return err.detail;
  if (Array.isArray(err?.detail)) return err.detail.map((d) => d.msg).join('; ');
  if (typeof err?.detail?.message === 'string') return err.detail.message; // e.g. { message, node_id, field }
  return err?.message || 'Request failed';
};

/**
 * Runs an action and returns { severity, text, data } for an Alert: info when the endpoint is still planned, success
 * with `doneText` when it ran, error with the API's message when it failed.
 */
export async function runAction(action, doneText) {
  try {
    const data = await action();
    if (isPreview(data)) return { severity: 'info', text: PLANNED_ACTION_TEXT, data: null };
    return { severity: 'success', text: typeof doneText === 'function' ? doneText(data) : doneText, data };
  } catch (err) {
    return { severity: 'error', text: errorText(err), data: null };
  }
}
