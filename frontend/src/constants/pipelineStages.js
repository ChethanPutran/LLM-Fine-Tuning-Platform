import { apiService } from "../services/api.jsx";

/*
 * Stage definitions (names, form fields, options, defaults, produced
 * artifacts) come from the backend: GET /pipelines/stages.  The frontend only
 * keeps the mapping from a stage id to the API calls that start it and read
 * its status.
 */

export const STAGE_TYPES = {
  DATA_COLLECTION: "data_collection",
  PREPROCESSING: "preprocessing",
  TOKENIZATION: "tokenization",
  TRAINING: "training",
  FINETUNING: "finetuning",
  EVALUATION: "evaluation",
  OPTIMIZATION: "optimization",
  DEPLOYMENT: "deployment",
};

const bind = (fn) => fn.bind(apiService);

const STAGE_API = {
  [STAGE_TYPES.DATA_COLLECTION]: {
    startApi: bind(apiService.createDataCollectionJob),
    statusApi: bind(apiService.getDataCollectionStatus),
  },
  [STAGE_TYPES.PREPROCESSING]: {
    startApi: bind(apiService.createPreprocessingJob),
    statusApi: bind(apiService.getPreprocessingStatus),
  },
  [STAGE_TYPES.TOKENIZATION]: {
    startApi: bind(apiService.createTokenizerJob),
    statusApi: bind(apiService.getTokenizerStatus),
  },
  [STAGE_TYPES.TRAINING]: {
    startApi: bind(apiService.createTrainingJob),
    statusApi: bind(apiService.getTrainingStatus),
  },
  [STAGE_TYPES.FINETUNING]: {
    startApi: bind(apiService.createFinetuningJob),
    statusApi: bind(apiService.getFinetuningStatus),
  },
  [STAGE_TYPES.EVALUATION]: {
    startApi: bind(apiService.createEvaluationJob),
    statusApi: bind(apiService.getEvaluationStatus),
  },
  [STAGE_TYPES.OPTIMIZATION]: {
    startApi: bind(apiService.createOptimizationJob),
    statusApi: bind(apiService.getOptimizationStatus),
  },
  [STAGE_TYPES.DEPLOYMENT]: {
    startApi: bind(apiService.createDeploymentJob),
    statusApi: bind(apiService.getDeploymentStatus),
  },
};

/**
 * Filled in place by loadStageDefinitions() before the app renders, so every
 * module that imported it sees the backend's definitions.
 */
export const STAGE_DEFINITIONS = [];

let loading = null;

export function loadStageDefinitions({ force = false } = {}) {
  if (loading && !force) return loading;
  loading = apiService
    .getStageCatalog()
    .then((data) => {
      const stages = Array.isArray(data?.stages) ? data.stages : [];
      if (!stages.length) throw new Error("The backend returned no pipeline stages");
      const defs = stages
        // A stage the frontend cannot start is not offered.
        .filter((s) => STAGE_API[s.id])
        .map((s) => ({
          fields: [],
          advancedFields: [],
          produces: [],
          ...s,
          ...STAGE_API[s.id],
        }));
      STAGE_DEFINITIONS.splice(0, STAGE_DEFINITIONS.length, ...defs);
      return STAGE_DEFINITIONS;
    })
    .catch((err) => {
      loading = null; // allow a retry
      throw err;
    });
  return loading;
}

export const getStageDefinition = (type) =>
  STAGE_DEFINITIONS.find((d) => d.id === type);

/** The backend's default for one field of a stage, or `fallback`. */
export function stageFieldDefault(type, key, fallback = undefined) {
  const def = getStageDefinition(type);
  const field = [...(def?.fields || []), ...(def?.advancedFields || [])]
    .find((f) => f.key === key);
  return field?.default ?? fallback;
}
