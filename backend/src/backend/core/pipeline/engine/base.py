"""Abstract strategies shared by the pipeline engine: retry delays and scheduling order."""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any

from backend.core.engines.runs.models import Pipeline


class RetryStrategy(Enum):
    FIXED = "fixed"
    EXPONENTIAL = "exponential"
    LINEAR = "linear"


class BaseRetryStrategy(ABC):
    """Abstract base class for retry strategies"""
    
    @abstractmethod
    def calculate_delay(self, attempt: int, config: dict[str, Any]) -> float:
        """Calculate delay before next retry"""
        pass


class SchedulingStrategy(ABC):
    """Strategy pattern for different scheduling algorithms"""
    
    @abstractmethod
    def schedule(self, pipeline: Pipeline, ready_nodes: list[str]) -> list[str]:
        """Return the order of ready nodes to execute"""
        pass