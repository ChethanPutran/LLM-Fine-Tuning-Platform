"""Errors of model import; each message says what to change."""


class ModelImportError(ValueError):
    """The model cannot be analysed or imported as asked."""


class SourceUnavailableError(ModelImportError):
    """The source is disabled on this server (package missing, or it would run untrusted code)."""


class RemoteCodeError(ModelImportError):
    """The model needs its own code (trust_remote_code), which is never run here."""


class AnalysisNotFoundError(LookupError):
    """No such analysis in the project, or it expired."""
