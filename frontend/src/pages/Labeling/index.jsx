// Labeling (d21 "Labeling"): /labeling lists the tasks, /labeling/:taskId is the labeling workspace of one.
import { useParams } from 'react-router-dom';
import TaskList from './TaskList';
import Workspace from './Workspace';

export default function Labeling() {
  const { taskId } = useParams();
  return taskId ? <Workspace key={taskId} taskId={taskId} /> : <TaskList />;
}
