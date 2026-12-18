// Colours of the data-step categories the backend names (DataStepSpec.category); presentation only.
export const CATEGORY_COLOR = { source: '#8E44AD', transform: '#007AFF', split: '#E07A00', output: '#1E7B34' };
export const categoryColor = (category) => CATEGORY_COLOR[category] || '#8E8E93';
