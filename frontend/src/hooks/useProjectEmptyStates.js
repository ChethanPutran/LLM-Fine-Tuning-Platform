// The empty-state copy of the current project (GET /workspace/empty-states, d21 "EmptyStates") for the screen `area`,
// and the project's other areas that are empty too. An area counts as empty when its own list endpoint answers an
// empty list; the screen showing `area` already knows its list, so that one is not fetched again.
import useApiData from './useApiData';
import { apiService } from '../services/api';
import { isPreview } from '../services/contractPreview';
import { listRuns } from '../pages/Runs/api';
import { listModels } from '../pages/Models/api';
import { listDeployments } from '../pages/Deployments/api';

const loadRuns = () => listRuns(1);
const loadDatasets = () => apiService.listDatasets();

export default function useProjectEmptyStates(area) {
  const copy = useApiData(() => apiService.getEmptyStates(), 'emptyStates');
  const lists = {
    runs: useApiData(loadRuns, area === 'runs' ? null : 'emptyStates|runs'),
    datasets: useApiData(loadDatasets, area === 'datasets' ? null : 'emptyStates|datasets'),
    models: useApiData(listModels, area === 'models' ? null : 'emptyStates|models'),
    deployments: useApiData(listDeployments, area === 'deployments' ? null : 'emptyStates|deployments'),
  };
  const areas = copy.data?.areas || [];
  const isEmpty = (name) => Array.isArray(lists[name]?.data) && lists[name].data.length === 0;
  return {
    project: copy.data ? { name: copy.data.project_name, label: copy.data.project_label } : null,
    current: areas.find((a) => a.area === area) || null,
    others: areas.filter((a) => a.area !== area && isEmpty(a.area)),
    preview: isPreview(copy.data),
    loading: copy.loading,
    error: copy.error,
  };
}
