// Training recipes (d21 "TrainingRecipe"): /recipes lists them, /recipes/:recipeId edits one.
import { useParams } from 'react-router-dom';
import RecipeEditor from './RecipeEditor';
import RecipeList from './RecipeList';

export default function Recipes() {
  const { recipeId } = useParams();
  return recipeId ? <RecipeEditor key={recipeId} recipeId={recipeId} /> : <RecipeList />;
}
