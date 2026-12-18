// Shared display formatting, so pages don't each carry their own copy.

/** An ISO time as local date and time; '' when missing or invalid. */
export function formatTime(iso) {
  if (!iso) return '';
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? '' : date.toLocaleString();
}

/** Steps done of total for a pipeline run, e.g. { done: 2, total: 3 }. */
export function runProgress(run) {
  const done = (run?.completed_nodes || []).length;
  const total = run?.nodes || (run?.steps || []).length;
  return { done, total };
}

/** A duration in seconds as "45s", "3m 05s" or "1h 02m"; '' when missing. */
export function formatDuration(seconds, { spaced = false } = {}) {
  // spaced: the designs' run headers, "3 m 12 s" (units apart, no zero padding).
  if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) return '';
  const s = Math.round(seconds);
  if (spaced) {
    if (s < 60) return `${s} s`;
    if (s < 3600) return `${Math.floor(s / 60)} m ${s % 60} s`;
    return `${Math.floor(s / 3600)} h ${Math.floor((s % 3600) / 60)} m`;
  }
  if (s < 60) return `${s}s`;
  const pad = (n) => String(n).padStart(2, '0');
  if (s < 3600) return `${Math.floor(s / 60)}m ${pad(s % 60)}s`;
  return `${Math.floor(s / 3600)}h ${pad(Math.floor((s % 3600) / 60))}m`;
}

/** A moment as the designs' run headers write it: "13 Dec 21:04" (local time); '' when missing. */
export function formatStamp(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return `${formatShortDate(iso)} ${d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit', hour12: false })}`;
}

/**
 * Bars for a run's step timeline: each step's offset and width as percentages of the run's span, and its duration in
 * seconds. A step still running ends at `now`; a step that has not started has no bar (left and width null).
 */
export function timelineBars(steps, now = Date.now(), { until } = {}) {
  // until (ms): where the span ends when that is later than the last step (now plus the time a running step has left).
  const ms = (iso) => {
    const t = iso ? new Date(iso).getTime() : NaN;
    return Number.isNaN(t) ? null : t;
  };
  const spans = (steps || []).map((step) => {
    const start = ms(step.started_at);
    const end = start === null ? null : (ms(step.ended_at) ?? Math.max(now, start));
    return { step, start, end };
  });
  const timed = spans.filter((s) => s.start !== null);
  if (!timed.length) return spans.map(({ step }) => ({ step, left: null, width: null, seconds: null }));
  const first = Math.min(...timed.map((s) => s.start));
  const total = Math.max(Math.max(...timed.map((s) => s.end), until ?? 0) - first, 1);
  return spans.map(({ step, start, end }) => (start === null
    ? { step, left: null, width: null, seconds: null }
    : {
      step,
      left: (100 * (start - first)) / total,
      width: Math.max((100 * (end - start)) / total, 0.5),
      seconds: (end - start) / 1000,
    }));
}

/**
 * A size in bytes as "512 B", "3.4 KB" or "120 MB"; '—' when missing. `minUnit` keeps a column in one unit or larger
 * ('MB' gives "0.4 MB").
 */
// `digits`: decimals to show (default: one below 10, none above, e.g. "1.9 MB", "45 MB").
export function formatBytes(bytes, minUnit = 'B', digits) {
  if (typeof bytes !== 'number' || !Number.isFinite(bytes)) return '—';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let value = bytes;
  let unit = 0;
  while ((value >= 1024 || unit < units.indexOf(minUnit)) && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  return `${value.toFixed(digits ?? (value < 10 && unit > 0 ? 1 : 0))} ${units[unit]}`;
}

// How long ago an ISO time was: "now", "6 min ago", "3 h ago", "yesterday", or the date.
/** How long ago `iso` was, relative to `now` (ms); '' when missing or invalid. */
export function formatAgo(iso, now = Date.now(), { short = false } = {}) {
  if (!iso) return '';
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return '';
  const minutes = Math.round((now - t) / 60000);
  if (minutes < 1) return 'now';
  if (minutes < 60) return `${minutes} ${short ? 'm' : 'min'} ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.round(hours / 24);
  if (days === 1) return 'yesterday';
  if (days < 7) return `${days} days ago`;
  return new Date(t).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
}

/** An ISO time as a short date, e.g. "12 Nov 2026"; '' when missing. */
export function formatDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
}

/** A large count as "86.6 M", "12.4 K" or "512"; '—' when missing. */
export function formatCount(n) {
  if (typeof n !== 'number' || !Number.isFinite(n)) return '—';
  if (Math.abs(n) >= 1e9) return `${(n / 1e9).toFixed(1)} B`;
  if (Math.abs(n) >= 1e6) return `${(n / 1e6).toFixed(1)} M`;
  if (Math.abs(n) >= 1e4) return `${(n / 1e3).toFixed(1)} K`;
  return n.toLocaleString();
}

/** A date as the design's lists show it: "Today", "Yesterday", or "Dec 15"; '' when missing. */
export function formatDay(iso, now = Date.now()) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const startOf = (t) => new Date(new Date(t).toDateString()).getTime();
  const days = Math.round((startOf(now) - startOf(d.getTime())) / 86400000);
  if (days === 0) return 'Today';
  if (days === 1) return 'Yesterday';
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

/** An ISO time as the designs' short date, "12 Oct"; '' when missing. */
export function formatShortDate(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
}

/** When something last happened, as the admin screens show it: "Now", "10 min ago", "2 h ago", "Yesterday", "Mon"
 * (within a week), else "12 Oct"; '' when missing. */
export function formatLastSeen(iso, now = Date.now()) {
  if (!iso) return '';
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return '';
  const minutes = Math.round((now - t) / 60000);
  if (minutes < 1) return 'Now';
  if (minutes < 60) return `${minutes} min ago`;
  if (minutes < 24 * 60) return `${Math.round(minutes / 60)} h ago`;
  const startOf = (v) => new Date(new Date(v).toDateString()).getTime();
  const days = Math.round((startOf(now) - startOf(t)) / 86400000);
  if (days <= 1) return 'Yesterday';
  if (days < 7) return new Date(t).toLocaleDateString('en-GB', { weekday: 'short' });
  return formatShortDate(iso);
}

/** An event time as the audit log shows it: "Today 11:42", "Yesterday 18:20", "Mon 17:11" (within a week), else
 * "12 Oct 09:02"; '' when missing. */
export function formatEventTime(iso, now = Date.now()) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const startOf = (v) => new Date(new Date(v).toDateString()).getTime();
  const days = Math.round((startOf(now) - startOf(d.getTime())) / 86400000);
  const time = d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
  let day = formatShortDate(iso);
  if (days === 0) day = 'Today';
  else if (days === 1) day = 'Yesterday';
  else if (days > 1 && days < 7) day = d.toLocaleDateString('en-GB', { weekday: 'short' });
  return `${day} ${time}`;
}

/** A due date as the classroom shows it: "Fri 9 Jan, 23:59"; '' when missing. */
export function formatDue(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const day = d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' }).replace(',', '');
  return `${day}, ${d.toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })}`;
}

/** The day something was sent, relative to today: "today", "yesterday", "3 days ago", else the date. */
export function formatSentDay(iso, now = Date.now()) {
  if (!iso) return '';
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return '';
  const startOf = (v) => new Date(new Date(v).toDateString()).getTime();
  const days = Math.round((startOf(now) - startOf(t)) / 86400000);
  if (days <= 0) return 'today';
  if (days === 1) return 'yesterday';
  if (days < 7) return `${days} days ago`;
  return formatShortDate(iso);
}

/** When an event happened, as the designs' feeds show it: "6 min ago", "2 h ago", "Yesterday", "Mon" (this week) or
 * "Dec 10"; '' when missing. */
export function formatFeedTime(iso, now = Date.now()) {
  if (!iso) return '';
  const t = new Date(iso).getTime();
  if (Number.isNaN(t)) return '';
  const day = formatDay(iso, now);
  if (day === 'Today') return formatAgo(iso, now);
  if (day === 'Yesterday') return day;
  const days = (now - t) / 86400000;
  return days < 7 ? new Date(t).toLocaleDateString(undefined, { weekday: 'short' }) : day;
}

/** A duration in seconds as the designs' tables show it: "45 s", "41 m", "1 h 12 m"; '—' when missing. */
export function formatSpan(seconds) {
  if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) return '—';
  const s = Math.round(seconds);
  if (s < 60) return `${s} s`;
  const m = Math.round(s / 60);
  if (m < 60) return `${m} m`;
  return `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, '0')} m`;
}

/** When something last changed, as the projects list shows it: "Today, 10:12", "Yesterday" or "Dec 14". */
export function formatModified(iso, now = Date.now()) {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  const day = formatDay(iso, now);
  if (day === 'Today') return `Today, ${d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })}`;
  if (day === 'Yesterday') return day;
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

/** A number as the designs write settings: small fractions in exponent form (3e-4), `decimals` fixes the rest (1.0). */
export function compactNumber(v, { digits = 0, decimals = null } = {}) {
  if (typeof v !== 'number') return v == null ? '' : String(v);
  if (!Number.isInteger(v) && Math.abs(v) < 0.01 && v !== 0) return v.toExponential(digits);
  return decimals == null ? String(v) : v.toFixed(decimals);
}
