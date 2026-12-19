"""Import a library model (torchvision, timm, Hugging Face) into Model Studio as an MGIR graph (ISS-0109).

The model is built on the meta device (no weights, nothing computed) and run once on meta tensors to record its
dataflow; library layers become components, the rest (attention blocks, layers that own weights directly) become
opaque external nodes. The analysis is stored for a day; the import job downloads the weights over the polite HTTP
client, creates the graph and binds every weight whose node maps exactly.

Modules: ``sources`` (tabs), ``hub`` (HTTP), ``builders`` (meta models), ``tracer`` (dataflow), ``mapping`` (modules
and functions to components), ``graph`` (MGIR), ``analyse``, ``store`` (analyses), ``weights``, ``job``, ``service``.
"""

from backend.core.engines.model_import.errors import (
    AnalysisNotFoundError,
    ModelImportError,
    RemoteCodeError,
    SourceUnavailableError,
)
from backend.core.engines.model_import.hub import ModelFiles, PoliteModelFiles
from backend.core.engines.model_import.job import ImportJobs
from backend.core.engines.model_import.service import ModelImportService
from backend.core.engines.model_import.store import (
    ImportAnalysisStore,
    get_import_analysis_store,
    reset_import_analysis_store,
)

__all__ = [
    "AnalysisNotFoundError",
    "ImportAnalysisStore",
    "ImportJobs",
    "ModelFiles",
    "ModelImportError",
    "ModelImportService",
    "PoliteModelFiles",
    "RemoteCodeError",
    "SourceUnavailableError",
    "get_import_analysis_store",
    "reset_import_analysis_store",
]
