"""Demo data (d21, ISS-0190): fills the real stores with a sample project so the screens show data from the database.

The contract examples in ``api/schemas`` stay in the code as API documentation only. This package is the other half of
that rule: it writes records modelled on those examples through the stores the API reads, into one clearly named
sample project. Nothing here claims live state: sweeps are stopped, automations are disabled, and nothing needs a
running container. Records that only make sense with a deployment or a trained model are not seeded.

Modules: ``context`` (what an area receives), ``project`` (the sample project and its dataset, graph and pipeline),
``training`` (recipe and sweep), ``data`` (labeling and a storage connection), ``studio`` (a disabled automation),
``runner`` (runs the areas once), ``__main__`` (the command line).
"""

from backend.seed.runner import SeedReport, seed_demo

__all__ = ["SeedReport", "seed_demo"]
