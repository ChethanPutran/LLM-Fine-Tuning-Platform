"""The collected document model."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class Document(BaseModel):
    """Data class for collected documents"""
    id: str
    content: str
    metadata: dict[str, Any]
    source: str
    timestamp: datetime = datetime.now()

    def to_dict(self) -> dict[str, Any]:
        """Convert Document to dictionary for easier serialization"""
        return {
            'id': self.id,
            'content': self.content,
            'metadata': {
                'url': self.metadata.get('url'),
                'title': self.metadata.get('title'),
                'author': self.metadata.get('author'),
                'published_date': self.metadata.get('published_date'),

            },
            'source': self.source,
            'timestamp': self.timestamp.isoformat()
        }
