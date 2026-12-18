// Sweeps (d21 "Sweeps"): /sweeps lists them, /sweeps/:sweepId shows one.
import { useParams } from 'react-router-dom';
import SweepDetail from './SweepDetail';
import SweepList from './SweepList';

export default function Sweeps() {
  const { sweepId } = useParams();
  return sweepId ? <SweepDetail key={sweepId} sweepId={sweepId} /> : <SweepList />;
}
