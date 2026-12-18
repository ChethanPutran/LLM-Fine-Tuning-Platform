// Compute (d21 "Compute"): the machines that run steps, 24 h utilisation, this month's cost by project and the
// cross-project job queue. Admin only.
import { useState } from 'react';
import {
  Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, LinearProgress, Typography,
} from '@mui/material';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import CodeBlock from '../../components/ui/CodeBlock';
import HorizontalBars from '../../components/ui/HorizontalBars';
import LineChart from '../../components/ui/LineChart';
import { isPreview } from '../../services/contractPreview';
import { useApiData } from '../../hooks/useApiData';
import { runAction } from '../../utils/plannedAction';
import { formatTime } from '../../utils/format';
import { getBackends, getCosts, getMachines, getQueue, getUtilization, registerMachine } from './api';
import MachinesTable from './MachinesTable';
import QueueTable from './QueueTable';

const money = (amount, currency) => new Intl.NumberFormat(undefined, { style: 'currency', currency, maximumFractionDigits: 0 }).format(amount);

const loadAll = async () => {
  const [backends, machines, utilization, costs, queue] = await Promise.all([
    getBackends(), getMachines(), getUtilization('gpu', 24), getCosts(), getQueue(),
  ]);
  return { backends, machines, utilization, costs, queue };
};

export default function Compute() {
  const { data, error, loading } = useApiData(loadAll);
  const [message, setMessage] = useState(null);
  const [registration, setRegistration] = useState(null);

  const register = async () => {
    const result = await runAction(registerMachine, 'Run the command on the new machine.');
    if (result.data) setRegistration(result.data);
    else setMessage(result);
  };

  if (loading) return <LinearProgress />;
  if (error) return <Alert severity="error">Could not load compute: {error}</Alert>;

  const { backends, machines, utilization, costs, queue } = data;
  const preview = [backends, machines, utilization, costs, queue].some(isPreview);
  const active = backends.find((b) => b.state === 'active');
  const planned = backends.filter((b) => b.state === 'coming_soon');
  const online = machines.filter((m) => m.status === 'online').length;
  const lost = machines.length - online;
  const top = Math.max(...costs.by_project.map((c) => c.amount), 1);

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={preview} />
        <Typography variant="caption" color="text.secondary" noWrap>
          {[active?.label, `${online} online`, lost ? `${lost} lost` : null].filter(Boolean).join(' · ')}
        </Typography>
        {planned.map((b) => (
          <Typography key={b.id} variant="caption" color="text.secondary" title={b.description} noWrap>
            {b.label} · coming soon
          </Typography>
        ))}
        <Button variant="contained" onClick={register}>Register Machine…</Button>
      </ToolbarActions>

      {message && <Alert severity={message.severity} onClose={() => setMessage(null)}>{message.text}</Alert>}

      <Panel title="Machines" bodySx={{ px: 0, pb: 0.5 }}>
        <MachinesTable machines={machines} />
      </Panel>

      <Box sx={{ display: 'grid', gap: 2, gridTemplateColumns: { xs: '1fr', md: 'minmax(0, 1.3fr) minmax(0, 1fr)' } }}>
        <Panel title="GPU utilisation, 24 h">
          <LineChart
            ariaLabel="GPU utilisation over 24 hours per machine"
            series={utilization.map((s) => ({ key: s.machine_id, label: s.name, points: s.points }))}
          />
        </Panel>
        <Panel
          title="Cost this month by project"
          actions={(
            <Typography variant="caption" color="text.secondary">
              {money(costs.total, costs.currency)}{costs.budget ? ` of ${money(costs.budget, costs.currency)}` : ''}
            </Typography>
          )}
        >
          <HorizontalBars
            ariaLabel="Compute cost this month by project"
            max={top}
            items={costs.by_project.map((c) => ({
              key: c.project_id,
              label: c.project_name,
              value: c.amount,
              display: money(c.amount, costs.currency),
              tip: `${c.project_name}: ${money(c.amount, costs.currency)} · ${c.gpu_hours} GPU hours`,
            }))}
          />
          <Typography variant="caption" color="text.secondary" component="div" sx={{ mt: 1 }}>{costs.basis}</Typography>
        </Panel>
      </Box>

      <Panel
        title="Job queue"
        actions={<Typography variant="caption" color="text.secondary">reservations must fit free memory before a step starts</Typography>}
        bodySx={{ px: 0, pb: 0.5 }}
      >
        <QueueTable queue={queue} />
      </Panel>

      <Dialog open={Boolean(registration)} onClose={() => setRegistration(null)} maxWidth="md" fullWidth>
        <DialogTitle>Register a machine</DialogTitle>
        <DialogContent>
          <Typography variant="body2" sx={{ mb: 1.5 }}>{registration?.instructions}</Typography>
          <CodeBlock title="Command" code={registration?.command || ''} />
          <Typography variant="caption" color="text.secondary">
            The join token expires {formatTime(registration?.token_expires_at)}.
          </Typography>
        </DialogContent>
        <DialogActions><Button onClick={() => setRegistration(null)}>Done</Button></DialogActions>
      </Dialog>
    </Box>
  );
}
