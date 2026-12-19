"""Model Studio: the MGIR graph format, component library, validation, code generation and graph training."""

# Importing the package registers the component packs and the external nodes, so every lookup sees the full library.
from backend.core.model_studio import component_packs, external

__all__ = ["component_packs", "external"]
