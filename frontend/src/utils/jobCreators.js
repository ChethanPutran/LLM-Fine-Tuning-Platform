import { apiService } from '../services/api';
import { stageFieldDefault as dflt } from '../constants/pipelineStages';

/**
 * One creator per stage type. All of them call the `/add` endpoint with
 * `autoExecute: false` — the job is registered but not started.
 */
export const JOB_CREATORS = {
  data_collection: (c) =>
    apiService.createDataCollectionJob({
      topic: c.topic,
      limit: c.limit || dflt('data_collection', 'limit'),
      config: {
        sources: c.sources?.length ? c.sources : dflt('data_collection', 'sources'),
        max_depth: c.max_depth,
        timeout: c.timeout,
        max_concurrency: c.max_concurrency,
        requests_per_second: c.requests_per_second,
      },
      autoExecute: false,
    }),

  preprocessing: (c) =>
    apiService.createPreprocessingJob({
      inputPath: c.input_path,
      config: c,
      autoExecute: false,
    }),

  tokenization: (c) =>
    apiService.createTokenizerJob({
      tokenizerType: c.tokenizer_type || dflt('tokenization', 'tokenizer_type'),
      datasetPath: c.corpus_path,
      vocabSize: c.vocab_size || dflt('tokenization', 'vocab_size'),
      config: c,
      autoExecute: false,
    }),

  training: (c) =>
    apiService.createTrainingJob({
      modelType: c.model_type || dflt('training', 'model_type'),
      modelName: c.model_name || '',
      datasetPath: c.dataset_path || '',
      taskType: c.model_type === 'bert' ? 'masked' : 'generation',
      config: c,
      autoExecute: false,
    }),

  finetuning: (c) =>
    apiService.createFinetuningJob({
      modelPath: c.base_model || '',
      modelName: c.model_name || '',
      modelType: c.model_type || 'gpt',
      datasetPath: c.dataset || '',
      taskType: c.task || 'generation',
      strategyType: c.strategy_type || dflt('finetuning', 'strategy_type'),
      config: c,
      autoExecute: false,
    }),

  evaluation: (c) =>
    apiService.createEvaluationJob({
      modelPath: c.model_path || '',
      datasetPath: c.dataset_path || '',
      params: {
        prompts: String(c.prompts || '').split('\n').map((p) => p.trim()).filter(Boolean),
        max_batches: Number(c.max_batches || dflt('evaluation', 'max_batches')),
      },
      autoExecute: false,
    }),

  optimization: (c) =>
    apiService.createOptimizationJob({
      modelPath: c.input_model,
      optimizationType: c.optimization_type || dflt('optimization', 'optimization_type'),
      config: c,
      autoExecute: false,
    }),

  deployment: (c) =>
    apiService.createDeploymentJob({
      modelPath: c.model_path,
      servingFramework: c.serving_framework || dflt('deployment', 'serving_framework'),
      deploymentTarget: c.deployment_target || dflt('deployment', 'deployment_target'),
      config: c,
      autoExecute: false,
    }),

  // Field names match BatchInferenceConfig; blank fields fall back to the backend defaults.
  batch_inference: (c) =>
    apiService.createBatchInferenceJob({
      config: Object.fromEntries(Object.entries(c).filter(([, v]) => v !== '' && v !== null && v !== undefined)),
      autoExecute: false,
    }),

  // Field names match ModelGraphStageConfig.
  model_graph: (c) =>
    apiService.createModelGraphStepJob({
      config: Object.fromEntries(Object.entries(c).filter(([, v]) => v !== '' && v !== null && v !== undefined)),
      autoExecute: false,
    }),
};