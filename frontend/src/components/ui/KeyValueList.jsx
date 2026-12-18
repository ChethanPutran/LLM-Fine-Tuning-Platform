// Facts as label / value rows in a compact borderless table. `rows` = [[label, value], ...]; rows that are falsy or have an
// empty value are left out. `mono` sets the values in the monospace font.
import { Table, TableBody, TableCell, TableRow } from '@mui/material';
import { MONO_STACK } from '../Theme.jsx';

export default function KeyValueList({ rows, labelWidth = 140, mono = false, sx }) {
  const shown = rows.filter(Boolean).filter(([, v]) => v !== null && v !== undefined && v !== '' && v !== false);
  return (
    <Table size="small" sx={sx}>
      <TableBody>
        {shown.map(([label, value]) => (
          <TableRow key={label}>
            <TableCell sx={{ color: 'text.secondary', width: labelWidth, verticalAlign: 'top', border: 0, px: 0, py: '3px' }}>{label}</TableCell>
            <TableCell sx={{ wordBreak: 'break-word', border: 0, px: 0, py: '3px', ...(mono && { fontFamily: MONO_STACK, fontSize: 12 }) }}>{value}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
