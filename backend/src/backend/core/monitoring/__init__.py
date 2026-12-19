"""Deployment monitoring (d21 Monitoring, D22 §3.4): request metrics of the model servers, prediction drift and alerts.

- ``scrape``: read a model server's ``/metrics`` and turn cumulative counters into increments;
- ``collector``: the per-minute background task filing increments into ``deployment_metric_buckets``;
- ``drift``: PSI of predicted-class shares against the newest evaluation report;
- ``alerts``: alert rules (with defaults) and the evaluator that opens and resolves alerts;
- ``service``: the Monitoring screen's views; ``store``: the tables (revision 0016).
"""

from backend.core.monitoring.collector import MetricsCollector, run_collector
from backend.core.monitoring.histogram import merge, percentile
from backend.core.monitoring.service import WINDOWS, MonitoringError, MonitoringService, traffic, traffic_24h
from backend.core.monitoring.store import MonitoringStore, get_monitoring_store, reset_monitoring_store

__all__ = [
    "WINDOWS",
    "MetricsCollector",
    "MonitoringError",
    "MonitoringService",
    "MonitoringStore",
    "get_monitoring_store",
    "merge",
    "percentile",
    "reset_monitoring_store",
    "run_collector",
    "traffic",
    "traffic_24h",
]
