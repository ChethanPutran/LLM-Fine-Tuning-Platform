"""Planned contracts: home build screens (docs/design/d21-screen-api-contracts.md)."""

from __future__ import annotations

from fastapi import APIRouter

from backend.api.schemas.common import ActorRef
from backend.api.schemas.empty_states import EmptyStateAction, EmptyStateCopy, ProjectEmptyStates
from backend.api.schemas.model_studio import ModalityTasks, WizardTask
from backend.api.schemas.notifications import (
    ActivityEvent,
    Notification,
    NotificationCounts,
    NotificationUpdate,
    ObjectRef,
)
from backend.api.schemas.pipelines import (
    PipelineCode,
    PipelineDefinition,
    PipelineDefinitionSummary,
    PipelineDefinitionWrite,
    PipelineDocEdge,
    PipelineDocNode,
    PipelineDocument,
    PipelineNodeRunState,
    PipelineRunState,
    ProjectLastRun,
    StepResources,
)
from backend.api.schemas.projects import (
    BestMetric,
    DeploymentHealthSummary,
    MetricValue,
    ModelCounts,
    ProductionModelCard,
    ProjectCandidate,
    ProjectDetail,
    ProjectOverview,
    RunCounts,
    RunMetricPoint,
)
from backend.api.schemas.workspace import OnboardingChecklist, OnboardingStep, SearchAction, SearchGroup, SearchItem

router = APIRouter()








































ActivityEvent.model_rebuild()
ActorRef.model_rebuild()
BestMetric.model_rebuild()
DeploymentHealthSummary.model_rebuild()
EmptyStateAction.model_rebuild()
EmptyStateCopy.model_rebuild()
MetricValue.model_rebuild()
ModalityTasks.model_rebuild()
ModelCounts.model_rebuild()
Notification.model_rebuild()
NotificationCounts.model_rebuild()
NotificationUpdate.model_rebuild()
ObjectRef.model_rebuild()
OnboardingChecklist.model_rebuild()
OnboardingStep.model_rebuild()
PipelineCode.model_rebuild()
PipelineDefinition.model_rebuild()
PipelineDefinitionSummary.model_rebuild()
PipelineDefinitionWrite.model_rebuild()
PipelineDocEdge.model_rebuild()
PipelineDocNode.model_rebuild()
PipelineDocument.model_rebuild()
PipelineNodeRunState.model_rebuild()
PipelineRunState.model_rebuild()
StepResources.model_rebuild()
ProductionModelCard.model_rebuild()
ProjectCandidate.model_rebuild()
ProjectDetail.model_rebuild()
ProjectEmptyStates.model_rebuild()
ProjectLastRun.model_rebuild()
ProjectOverview.model_rebuild()
RunCounts.model_rebuild()
RunMetricPoint.model_rebuild()
SearchAction.model_rebuild()
SearchGroup.model_rebuild()
SearchItem.model_rebuild()
WizardTask.model_rebuild()

# The automations list and run history as the design shows them.

# The sample projects as the Onboarding design shows them.


