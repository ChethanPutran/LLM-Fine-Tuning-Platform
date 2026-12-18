// Audit log (d21 "AuditLog"): who changed what, filterable, newest first, with details and CSV export.
import { useCallback, useState } from 'react';
import {
  Alert, Box, Button, Chip, LinearProgress, Link, Paper, Table, TableBody, TableCell, TableHead, TableRow, Typography,
} from '@mui/material';
import { PreviewBadge, ToolbarActions } from '../../components/ui';
import InitialsAvatar from '../../components/ui/InitialsAvatar';
import { isPreview } from '../../services/contractPreview';
import { useApiData } from '../../hooks/useApiData';
import { PLANNED_ACTION_TEXT, errorText } from '../../utils/plannedAction';
import { formatTime } from '../../utils/format';
import { exportEvents, getEvents, loadFacets } from './api';
import AuditFilters from './AuditFilters';
import { queryOf } from './filters';
import EventDetailsDialog from './EventDetailsDialog';

const PAGE = 12;

// Presentation only: the chip colour of an action, by what kind of change it is.
const actionColor = (action) => {
  if (/deleted|revoked|removed|disabled/.test(action)) return 'error';
  if (/rotated|stopped/.test(action)) return 'warning';
  if (/role_changed|token_created|invite/.test(action)) return 'info';
  if (/promoted|deployment_created|created|added|enabled|installed|imported|started/.test(action)) return 'success';
  return 'default';
};

export default function AuditLog() {
  const { data: meta, error: metaError, loading: metaLoading } = useApiData(loadFacets);
  const [filters, setFilters] = useState({ actor_id: '', action: '', resource_type: '', window: '7' });
  // Cursors of the pages before the current one; the current page's cursor is the last entry.
  const [cursors, setCursors] = useState([null]);
  const [details, setDetails] = useState(null);
  const [message, setMessage] = useState(null);

  const cursor = cursors[cursors.length - 1];
  const loadPage = useCallback(
    () => getEvents({ ...queryOf(filters), limit: PAGE, cursor: cursor || undefined }),
    [filters, cursor],
  );
  const { data: page, error, loading } = useApiData(loadPage);

  const changeFilters = (next) => { setFilters(next); setCursors([null]); };

  const download = async () => {
    try {
      const blob = await exportEvents(queryOf(filters));
      if (isPreview(blob)) { setMessage({ severity: 'info', text: PLANNED_ACTION_TEXT }); return; }
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'audit-log.csv';
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setMessage({ severity: 'error', text: errorText(err) });
    }
  };

  if (metaLoading) return <LinearProgress />;
  if (metaError) return <Alert severity="error">Could not load the audit log: {metaError}</Alert>;
  const { facets, users } = meta;
  const actionLabel = (id) => facets.actions.find((a) => a.id === id)?.label || id.replace(/_/g, ' ');
  const items = page?.items || [];
  const first = (cursors.length - 1) * PAGE + 1;

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(facets) || isPreview(page)} />
        <Typography variant="caption" color="text.secondary" noWrap>
          Every change to projects, models, deployments, access and secrets
        </Typography>
        <Button variant="outlined" onClick={download}>Export CSV</Button>
      </ToolbarActions>

      {message && <Alert severity={message.severity} onClose={() => setMessage(null)}>{message.text}</Alert>}

      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <AuditFilters filters={filters} onChange={changeFilters} facets={facets} users={users} />
        <Box sx={{ flexGrow: 1 }} />
        {page && <Typography variant="caption" color="text.secondary">{page.total} events</Typography>}
      </Box>

      <Paper variant="outlined" sx={{ borderRadius: '10px', overflow: 'hidden' }}>
        {loading && <LinearProgress />}
        {error && <Alert severity="error">{error}</Alert>}
        {!loading && !error && items.length === 0 && (
          <Typography variant="body2" color="text.secondary" sx={{ p: 2 }}>No events match these filters.</Typography>
        )}
        {items.length > 0 && (
          <Table size="small" aria-label="Audit events">
            <TableHead>
              <TableRow>
                <TableCell>Time</TableCell>
                <TableCell>Actor</TableCell>
                <TableCell>Action</TableCell>
                <TableCell>Resource</TableCell>
                <TableCell>IP / client</TableCell>
                <TableCell />
              </TableRow>
            </TableHead>
            <TableBody>
              {items.map((ev) => (
                <TableRow key={ev.id} hover>
                  <TableCell sx={{ whiteSpace: 'nowrap', color: 'text.secondary' }}>{formatTime(ev.at)}</TableCell>
                  <TableCell sx={{ whiteSpace: 'nowrap' }}>
                    <Box sx={{ display: 'inline-flex', alignItems: 'center', gap: 1 }}>
                      <InitialsAvatar name={ev.actor?.name} id={ev.actor?.id} size={22} muted={ev.actor?.kind === 'system'} />
                      {ev.actor?.name}
                    </Box>
                  </TableCell>
                  <TableCell>
                    <Chip size="small" label={actionLabel(ev.action)} color={actionColor(ev.action)} variant="outlined"
                      sx={{ height: 20, fontSize: 11, fontWeight: 600 }} />
                    {ev.outcome !== 'success' && (
                      <Typography component="span" variant="caption" color="error.main" sx={{ ml: 1 }}>{ev.outcome}</Typography>
                    )}
                  </TableCell>
                  <TableCell>{ev.summary}</TableCell>
                  <TableCell sx={{ fontFamily: 'monospace', fontSize: 11, color: 'text.secondary' }}>
                    {[ev.ip, ev.client].filter(Boolean).join(' · ')}
                  </TableCell>
                  <TableCell align="right">
                    <Link component="button" variant="body2" onClick={() => setDetails(ev.id)}>Details</Link>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>

      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
        <Typography variant="caption" color="text.secondary">
          {items.length ? `Showing ${first}–${first + items.length - 1} of ${page.total}` : ''}
        </Typography>
        <Box sx={{ flexGrow: 1 }} />
        <Button size="small" variant="outlined" disabled={cursors.length < 2} onClick={() => setCursors(cursors.slice(0, -1))}>Previous</Button>
        <Button size="small" variant="outlined" disabled={!page?.next_cursor} onClick={() => setCursors([...cursors, page.next_cursor])}>Next</Button>
      </Box>

      <Alert severity="info" icon={false}>
        Events are kept for {facets.retention_days} days and can&apos;t be edited or deleted, even by admins. Secret values
        are never written to the log.
      </Alert>

      {details && <EventDetailsDialog eventId={details} actionLabel={actionLabel} onClose={() => setDetails(null)} />}
    </Box>
  );
}
