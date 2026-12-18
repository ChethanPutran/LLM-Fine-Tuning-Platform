"""Planned API: the contracts of the proposed screens, written before their implementation (docs/design/d21).

Each planned endpoint is declared with its request and response models (with examples), so it appears in the OpenAPI
document (/docs, /openapi.json) and the frontend can build against it, while it answers ``501 Not Implemented``. When
the backend implements one, it moves to the owning ``api/routes`` module with the same path and models and its
``planned(...)`` entry is deleted.
"""
