"""API schemas: the request and response models of implemented routes, one module per area.

Routes, controllers and services import their models from here. ``api/planned`` holds only the contracts of routes
that still answer 501, and imports what it shares from here; nothing here imports ``api/planned``.
"""
