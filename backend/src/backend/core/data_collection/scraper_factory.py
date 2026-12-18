"""Factory that maps a scraper type name to its scraper class."""

from typing import ClassVar

from .base import BaseScraper
from .book_scraper import BookScraper
from .config import BaseConfig
from .web_scraper import WebScraper


class ScraperFactory:
    """Factory pattern for creating scrapers"""
    
    _scrapers: ClassVar = {
        'web': WebScraper,
        'book': BookScraper,
        'upload': BaseScraper  # Placeholder for file upload scraper
    }
    
    @classmethod
    def get_scraper(cls, scraper_type: str, config: BaseConfig) -> BaseScraper:
        """Get scraper instance by type"""
        scraper_class = cls._scrapers.get(scraper_type)
        if not scraper_class:
            raise ValueError(f"Unknown scraper type: {scraper_type}")
        return scraper_class(config)
    
    @classmethod
    def register_scraper(cls, name: str, scraper_class: type[BaseScraper]) -> None:
        """Register new scraper type"""
        cls._scrapers[name] = scraper_class