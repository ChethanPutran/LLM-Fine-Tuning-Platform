// The designs' plain tables inside a card: no header tint, 6 px × 8 px head cells, 7 px × 8 px body cells.
export const COMPACT_TABLE_SX = {
  '& th': { bgcolor: 'transparent', p: '6px 8px', borderBottomColor: 'divider', lineHeight: 'normal' },
  '& td': { p: '7px 8px', borderBottomColor: 'gridline', fontVariantNumeric: 'tabular-nums', lineHeight: 'normal' },
};
