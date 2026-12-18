// Facts as label / value rows in a compact table. `rows` = [[label, value], ...]; rows with an empty value are left out.
import { Table, TableBody, TableCell, TableRow } from '@mui/material';

export default function KeyValueList({ rows, labelWidth = 140, sx }) {
  const shown = rows.filter(([, v]) => v !== null && v !== undefined && v !== '' && v !== false);
  return (
    <Table size="small" sx={sx}>
      <TableBody>
        {shown.map(([label, value]) => (
          <TableRow key={label}>
            <TableCell sx={{ color: 'text.secondary', width: labelWidth, verticalAlign: 'top' }}>{label}</TableCell>
            <TableCell sx={{ wordBreak: 'break-word' }}>{value}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
