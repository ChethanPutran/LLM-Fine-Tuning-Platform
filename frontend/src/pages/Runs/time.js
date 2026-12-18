// Times of the run screens. The run store writes some times without a zone (UTC), others with one; a time without a
// zone is read as UTC, not local.

/** A Date for an ISO time; a time without a zone is UTC. */
export const utcDate = (iso) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(String(iso)) ? iso : `${iso}Z`);

/** Seconds from `start` to `end` (or now). */
export const secondsBetween = (start, end) => (start ? ((end ? utcDate(end) : new Date()) - utcDate(start)) / 1000 : null);
