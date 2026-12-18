// Helpers for stage-catalog-style fields (GET /pipelines/stages, export format options) used outside the builder.

/** A field's value key: `key` in the stage catalog, `name` in some contracts. */
export const fieldKey = (f) => f.key ?? f.name;

/** A field's label: its `label`, else its key as words. */
export const fieldLabel = (f) => f.label ?? String(fieldKey(f)).replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase());

/** Initial values: each field's catalog default. */
export const catalogDefaults = (fields) =>
  Object.fromEntries(fields.filter((f) => f.default !== undefined && f.default !== null).map((f) => [fieldKey(f), f.default]));
