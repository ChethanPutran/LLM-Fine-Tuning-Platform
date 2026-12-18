// Helpers for stage catalog fields (GET /pipelines/stages) used outside the pipeline builder.

/** Initial values: each field's catalog default. */
export const catalogDefaults = (fields) =>
  Object.fromEntries(fields.filter((f) => f.default !== undefined && f.default !== null).map((f) => [f.key, f.default]));
