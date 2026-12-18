// One training recipe (d21 "TrainingRecipe"): its settings as a form driven by the training stage's catalog fields
// (GET /pipelines/stages) or as YAML rendered by the backend, the estimate, Save (a new revision) and Run.
import { useState } from 'react';
import { Alert, Box, Button, LinearProgress, Paper, TextField, Typography } from '@mui/material';
import { PlayArrow } from '@mui/icons-material';
import { useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import ActionNotice from '../../components/ui/ActionNotice';
import KeyValueList from '../../components/ui/KeyValueList';
import ScreenHeader from '../../components/ui/ScreenHeader';
import SegmentedControl from '../../components/ui/SegmentedControl';
import { getStageDefinition } from '../../constants/pipelineStages';
import useApiData from '../../hooks/useApiData';
import usePlannedAction from '../../hooks/usePlannedAction';
import { isPreview } from '../../services/contractPreview';
import StageConfig from '../Dashboard/components/StageConfig';
import { estimateRecipe, getRecipe, runRecipe, saveRecipe } from './api';
import EstimatePanel from './EstimatePanel';

const VIEWS = [{ id: 'form', label: 'Form' }, { id: 'yaml', label: 'YAML' }];
const BINDINGS = ['name', 'model_graph_id', 'graph_revision', 'model_name', 'dataset_id', 'dataset_version'];

const show = (v) => (typeof v === 'object' && v !== null ? JSON.stringify(v) : String(v));

export default function RecipeEditor({ recipeId }) {
  const navigate = useNavigate();
  const recipe = useApiData(() => getRecipe(recipeId), `recipe|${recipeId}`);
  const r = recipe.data;
  const [view, setView] = useState('form');
  const [edits, setEdits] = useState(null);
  const [yamlEdit, setYamlEdit] = useState(null);
  // A recipe bound to a Model Studio graph trains it: the catalog's model_type / model_graph fields say so.
  const bound = r?.model_graph_id ? { model_type: 'graph', model_graph: r.model_graph_id } : {};
  const settings = edits ?? { ...bound, ...(r?.settings || {}) };
  const [estimateFor, setEstimateFor] = useState(null);
  const estimate = useApiData(() => estimateRecipe(recipeId, estimateFor), `est|${recipeId}|${JSON.stringify(estimateFor)}`);
  const action = usePlannedAction();

  // The training stage as the catalog defines it, every field shown (a recipe is all settings); no outputs to name.
  const stage = getStageDefinition('training');
  const formStage = stage ? { ...stage, fields: [...stage.fields, ...(stage.advancedFields || [])], advancedFields: [], produces: [] } : null;
  const catalogKeys = new Set([...(stage?.fields || []), ...(stage?.advancedFields || [])].map((f) => f.key));
  const outside = Object.entries(settings).filter(([k]) => !catalogKeys.has(k) && !k.startsWith('__'));

  const bindings = r ? Object.fromEntries(BINDINGS.map((k) => [k, r[k] ?? null])) : {};
  const dirty = edits !== null || yamlEdit !== null;

  const save = async () => {
    const body = view === 'yaml' && yamlEdit !== null ? { ...bindings, settings: null, yaml: yamlEdit } : { ...bindings, settings, yaml: null };
    const saved = await action.run(() => saveRecipe(recipeId, body), (res) => `Saved as revision ${res.revision}.`);
    if (saved) { setEdits(null); setYamlEdit(null); recipe.reload(); }
  };
  const run = async () => {
    const accepted = await action.run(() => runRecipe(recipeId, { compute_target_id: null, evaluate: true }), 'Run started.');
    if (accepted?.execution_id) navigate('/dashboard?tab=runs');
  };

  if (recipe.error) return <Alert severity="error">{recipe.error}</Alert>;
  if (!r) return <LinearProgress />;

  const subtitle = [
    r.model_graph_id ? `Model: ${r.model_graph_id}${r.graph_revision ? ` rev ${r.graph_revision}` : ''}` : r.model_name ? `Model: ${r.model_name}` : null,
    r.dataset_id ? `data: ${r.dataset_id}${r.dataset_version ? ` ${r.dataset_version}` : ''}` : null,
    `revision ${r.revision}`,
    r.edits_since_last_run ? `${r.edits_since_last_run} edit${r.edits_since_last_run === 1 ? '' : 's'} since last run` : null,
  ].filter(Boolean).join(' · ');

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 1.5, maxWidth: 1400 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(r) || isPreview(estimate.data)} />
        <SegmentedControl ariaLabel="View" value={view} onChange={setView} options={VIEWS} />
        <Button variant="outlined" size="small" disabled={action.busy || !dirty} onClick={save}>Save</Button>
        <Button variant="contained" size="small" startIcon={<PlayArrow />} disabled={action.busy} onClick={run}>Run</Button>
      </ToolbarActions>
      <ScreenHeader back={{ to: '/recipes', label: 'Recipes' }} title={`Recipe: ${r.name}`} subtitle={subtitle} />
      <ActionNotice notice={action.notice} onClose={action.clear} />

      <Box sx={{ display: 'flex', gap: 2, alignItems: 'flex-start' }}>
        <Box sx={{ flexGrow: 1, minWidth: 0, display: 'flex', flexDirection: 'column', gap: 2 }}>
          {view === 'form' ? (
            <>
              {formStage ? (
                <Box sx={{ '& > .MuiCard-root': { borderRadius: '10px' } }}>
                  <StageConfig key={recipeId} stage={formStage} config={settings} onConfigChange={setEdits} artifacts={[]} />
                </Box>
              ) : <Alert severity="warning">The training stage is not in the stage catalog.</Alert>}
              {outside.length > 0 && (
                <Panel title="Other settings in this recipe">
                  <Typography variant="caption" color="text.secondary" component="div" sx={{ mb: 1 }}>
                    These keys are not training stage fields in the catalog yet, so they are shown read only.
                  </Typography>
                  <KeyValueList labelWidth={190} mono rows={outside.map(([k, v]) => [k, show(v)])} />
                </Panel>
              )}
            </>
          ) : (
            <Paper variant="outlined" sx={{ borderRadius: '10px', p: 1.5 }}>
              <TextField
                multiline fullWidth minRows={18} value={yamlEdit ?? r.yaml} onChange={(e) => setYamlEdit(e.target.value)}
                slotProps={{ input: { sx: { fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace', fontSize: 12 } }, htmlInput: { 'aria-label': 'Recipe YAML', spellCheck: false } }}
              />
              <Typography variant="caption" color="text.secondary">Saving from here sends the YAML; the backend validates it against the training settings.</Typography>
            </Paper>
          )}
        </Box>
        <EstimatePanel
          estimate={estimate.data}
          loading={estimate.loading}
          error={estimate.error}
          onRefresh={() => (dirty ? setEstimateFor(settings) : estimate.reload())}
          onApply={(patch) => { setEdits({ ...settings, ...patch }); setView('form'); }}
        />
      </Box>
    </Box>
  );
}
