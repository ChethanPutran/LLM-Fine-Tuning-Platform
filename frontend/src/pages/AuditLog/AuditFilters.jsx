// The filter row: person, action, resource type and time window. Options come from GET /audit/facets and
// GET /auth/users; the time windows are the screen's own choices.
import { Box } from '@mui/material';
import FilterSelect from '../../components/ui/FilterSelect';
import { WINDOWS } from './filters';


export default function AuditFilters({ filters, onChange, facets, users }) {
  const set = (key) => (value) => onChange({ ...filters, [key]: value });
  return (
    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
      <FilterSelect variant="inline" minWidth={148} label="Person" value={filters.actor_id} onChange={set('actor_id')} allLabel="Anyone"
        options={users.map((u) => ({ id: u.id, label: u.name }))} />
      <FilterSelect variant="inline" minWidth={148} label="Action" value={filters.action} onChange={set('action')} allLabel="All actions" options={facets.actions} />
      <FilterSelect variant="inline" minWidth={148} label="Resource" value={filters.resource_type} onChange={set('resource_type')} allLabel="All" options={facets.resource_types} />
      <FilterSelect variant="inline" minWidth={148} label="Dates" value={filters.window} onChange={set('window')} options={WINDOWS} />
    </Box>
  );
}
