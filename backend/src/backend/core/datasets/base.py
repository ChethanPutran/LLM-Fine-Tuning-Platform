"""Abstract torch dataset with load, train and eval accessors."""

from abc import abstractmethod
from typing import Any

from torch.utils.data import Dataset


class BaseDataset(Dataset[Any]):
    """Base class for datasets"""
    
    @abstractmethod
    def load_data(self) -> Any:
        """Load data from source"""
        raise NotImplementedError("Must implement load_data method")
    
    @abstractmethod
    def get_train_data(self) -> Any:
        """Get training data"""
        pass
    
    @abstractmethod
    def get_eval_data(self) -> Any:
        """Get evaluation data"""
        pass