"""Route dependencies of the admin screens (Compute, Bundle): the stores their services use, replaceable in tests."""

from __future__ import annotations

from backend.core.bundles.import_store import ImportStore, get_import_store
from backend.core.compute.registration_store import RegistrationStore, get_registration_store
from backend.core.compute.samples import SampleStore, get_sample_store


def get_samples() -> SampleStore:
    return get_sample_store()


def get_machine_registrations() -> RegistrationStore:
    return get_registration_store()


def get_bundle_imports() -> ImportStore:
    return get_import_store()
