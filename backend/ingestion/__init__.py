"""
Ingestion package for web content scraping and vectorization.

Public API:
    run_ingestion: Main entry point for the ingestion pipeline
    
Modules:
    url_discovery: URL discovery strategies (sitemap, crawling)
    content_scraper: Web scraping with Crawl4AI
    document_processor: Document chunking and embedding
    vectorizer: Main pipeline orchestrator
"""

from ingestion.vectorizer import run_ingestion

__all__ = ["run_ingestion"]
