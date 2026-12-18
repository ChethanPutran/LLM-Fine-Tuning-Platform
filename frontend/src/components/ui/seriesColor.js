// Series colours of the line charts, shared by a chart and a legend drawn outside it.

/** The theme colour of series number `i`, the same in the legend and the chart. `palette = 'design'` is the admin
 * designs' order (blue, orange, purple, ...). */
export const seriesColor = (theme, i, palette = 'default') => {
  const p = theme.palette;
  const colors = palette === 'design'
    ? [p.primary.main, p.orange.main, p.secondary.main, p.success.main, p.error.main, p.info.main]
    : [p.primary.main, p.warning.main, p.secondary.main, p.success.main, p.error.main, p.info.main];
  return colors[i % 6];
};
