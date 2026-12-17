"""Model Studio: the MGIR graph format, component library, validation, code generation and graph training."""

# Importing the package registers the component packs, so every lookup sees the full library.
from backend.core.model_studio import component_packs

__all__ = ["component_packs"]
