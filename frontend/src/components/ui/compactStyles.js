// The designs' compact controls (admin screens). Table: 12 px text, 6 px 8 px head cells on white, 7 px 8 px body
// cells. Input (.inp): 26 px high, 12 px text, 5 px corners. Field label (.sec): 11 px semibold grey above a control.
export const compactTableSx = {
  '& .MuiTableCell-root': { p: '7px 8px', fontSize: 12 },
  '& .MuiTableCell-head': { p: '6px 8px', fontSize: 11, bgcolor: 'transparent' },
};

export const compactInputSx = {
  '& .MuiInputBase-root': { minHeight: 26, fontSize: 12, borderRadius: '5px' },
  '& .MuiInputBase-input, & .MuiSelect-select': { py: '4px', px: '8px' },
  '& .MuiSelect-select': { pr: '24px !important' },
};

export const fieldLabelSx = { fontSize: 11, fontWeight: 600, color: 'text.secondary' };
