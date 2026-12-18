// Where a dataset goes in the pipeline builder: text goes through preprocessing first; tables and image folders train
// a Model Studio graph. Shared by the Datasets list and the dataset explorer.
export const builderTarget = (dataset) => (dataset.kind === 'text'
  ? { stage: 'preprocessing', config: { input_path: dataset.path }, label: 'Preprocess' }
  : { stage: 'training', config: { model_type: 'graph', dataset_path: dataset.path }, label: 'Train a graph' });
