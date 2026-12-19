// The project's saved training recipes; opening one goes to its editor. Federated training (the Federated screen,
// item "Recipes") opens from the toolbar.
import { Alert, Box, Button, LinearProgress, Table, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material';
import { Link as RouterLink, useNavigate } from 'react-router-dom';
import { Panel, PreviewBadge, ToolbarActions } from '../../components/ui';
import useApiData from '../../hooks/useApiData';
import { isPreview } from '../../services/contractPreview';
import { formatTime } from '../../utils/format';
import { listRecipes } from './api';

export default function RecipeList() {
  const navigate = useNavigate();
  const recipes = useApiData(listRecipes);
  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2, maxWidth: 1280 }}>
      <ToolbarActions>
        <PreviewBadge show={isPreview(recipes.data)} />
        <Button variant="outlined" component={RouterLink} to="/federated">Federated Training</Button>
      </ToolbarActions>
      {recipes.loading && <LinearProgress />}
      {recipes.error && <Alert severity="error">{recipes.error}</Alert>}
      <Panel title="Training recipes" bodySx={{ px: 0, pb: 0.5 }}>
        {recipes.data?.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ px: 2, pb: 1.5 }}>No recipes yet.</Typography>
        ) : (
          <Table size="small" aria-label="Recipes">
            <TableHead>
              <TableRow>
                <TableCell>Recipe</TableCell>
                <TableCell align="right">Revision</TableCell>
                <TableCell>Model graph</TableCell>
                <TableCell>Dataset</TableCell>
                <TableCell>Updated</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(recipes.data || []).map((r) => (
                <TableRow key={r.id} hover sx={{ cursor: 'pointer' }} onClick={() => navigate(`/recipes/${encodeURIComponent(r.id)}`)}>
                  <TableCell sx={{ fontWeight: 600 }}>{r.name}</TableCell>
                  <TableCell align="right">{r.revision}</TableCell>
                  <TableCell>{r.model_graph_id || '—'}</TableCell>
                  <TableCell>{r.dataset_id || '—'}</TableCell>
                  <TableCell>{formatTime(r.updated_at)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Panel>
    </Box>
  );
}
