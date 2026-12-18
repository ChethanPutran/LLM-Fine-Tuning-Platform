// How the Sweeps screen writes a sweep's strategy, objective and parameter values.
export const STRATEGY = { grid: 'Grid search', random: 'Random search', bayesian: 'Bayesian search' };
export const DIRECTION = { maximize: 'maximise', minimize: 'minimise' };

/** A parameter value: small floats in exponent form (3e-4), the rest as they are. */
export const paramValue = (v) => {
  if (typeof v !== 'number') return String(v);
  if (!Number.isInteger(v) && Math.abs(v) < 0.01) return v.toExponential(0);
  return String(v);
};

/** 'lr 3e-4 · batch 32 · r 16' with the search space's labels. */
export const paramSummary = (params, space) =>
  space.filter((p) => p.key in params).map((p) => `${p.label} ${paramValue(params[p.key])}`).join(' · ');

export const objectiveText = (v) => (v == null ? '—' : Number(v).toFixed(3));
