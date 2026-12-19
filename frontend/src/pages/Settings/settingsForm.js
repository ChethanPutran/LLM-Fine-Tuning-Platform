// Pure helpers of the Settings form: which edited values to send, and the backend's validation errors by field key.
// Limits are not checked here: the backend validates (PATCH /settings/runtime) and its 422 names the field.

// The edited values of editable fields that differ from the value in effect, as numbers ({ KEY: value }).
export function changedValues(fields, drafts) {
  const changes = {};
  for (const field of fields) {
    if (!field.editable || !(field.key in drafts)) continue;
    const text = String(drafts[field.key]).trim();
    const value = text === '' ? NaN : Number(text);
    if (value !== field.value) changes[field.key] = Number.isNaN(value) ? text : value;
  }
  return changes;
}

// FastAPI's 422 body ({ detail: [{ loc: ['body', KEY], msg }] }) as { KEY: message }; other errors under '' .
export function fieldErrors(err) {
  const detail = err?.detail;
  if (!Array.isArray(detail)) {
    return { '': typeof detail === 'string' ? detail : err?.message || 'Request failed' };
  }
  const errors = {};
  for (const item of detail) {
    const loc = Array.isArray(item?.loc) ? item.loc : [];
    const key = loc.length > 1 ? String(loc[loc.length - 1]) : '';
    errors[key] = errors[key] ? `${errors[key]}; ${item.msg}` : String(item?.msg || 'Invalid value');
  }
  return errors;
}
