// Rows compared across columns (runs, versions): a label column, one column per item, an optional marked best cell
// per row. columns: [{ key, label }]; rows: [{ key, label, values: { [columnKey]: node }, best?: columnKey }].
// `sx` styles the table (e.g. cardTableSx); `labelColor` colours the row labels (grey by default).
import { Table, TableBody, TableCell, TableHead, TableRow } from '@mui/material';

export default function ComparisonTable({ columns, rows, labelHeader = '', ariaLabel, sx, labelColor = 'text.secondary' }) {
  return (
    <Table size="small" aria-label={ariaLabel} sx={sx}>
      <TableHead>
        <TableRow>
          <TableCell>{labelHeader}</TableCell>
          {columns.map((c) => <TableCell key={c.key} align="right">{c.label}</TableCell>)}
        </TableRow>
      </TableHead>
      <TableBody>
        {rows.map((r) => (
          <TableRow key={r.key}>
            <TableCell sx={{ color: labelColor }}>{r.label}</TableCell>
            {columns.map((c) => (
              <TableCell key={c.key} align="right" sx={{ fontWeight: r.best === c.key ? 700 : 400, fontVariantNumeric: 'tabular-nums' }}>
                {r.values[c.key] ?? '—'}{r.best === c.key ? ' ▲' : ''}
              </TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
