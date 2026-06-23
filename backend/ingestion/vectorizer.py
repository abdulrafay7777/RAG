"""
Web content ingestion pipeline - Main orchestrator.

This module coordinates the complete ingestion pipeline by delegating
to specialized modules for each concern:

- url_discovery: URL discovery strategies (sitemap, crawling)
- content_scraper: Web scraping with Crawl4AI
- document_processor: Chunking, embedding, vector store

Usage:
    python -m ingestion.vectorizer              # Full website crawl
    python -m ingestion.vectorizer --sitemap    # Sitemap only
"""

import os
import sys

import nest_asyncio
from dotenv import load_dotenv

from config.settings import settings
from ingestion.url_discovery import SitemapDiscovery, CrawlDiscovery
from ingestion.content_scraper import BatchScraper
from ingestion.document_processor import DocumentProcessor

# Apply nest_asyncio to prevent event loop issues
nest_asyncio.apply()
load_dotenv()

# Configuration
SITEMAP_URL = "https://netsoltech.com/sitemap.xml"
BASE_URL = "https://netsoltech.com"
EXCLUDED_LOCALES = ("/en-us/", "/en-gb/", "/de/", "/es/", "/id/", "/th/", "/fr/", "/ar/")
EXCLUDED_EXTENSIONS = (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".css", ".js", ".zip", ".xml")
MAX_CRAWL_DEPTH = 3
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120


class IngestionPipeline:
    """Orchestrates the complete ingestion workflow."""
    
    def __init__(self, crawl_mode: str = "full"):
        """
        Initialize ingestion pipeline.
        
        Args:
            crawl_mode: "full" for complete crawl, "sitemap" for sitemap only
        """
        self.crawl_mode = crawl_mode
        
        # Initialize components based on mode
        if crawl_mode == "full":
            self.url_discoverer = CrawlDiscovery(
                base_url=BASE_URL,
                excluded_locales=EXCLUDED_LOCALES,
                excluded_extensions=EXCLUDED_EXTENSIONS,
                max_depth=MAX_CRAWL_DEPTH
            )
        else:
            self.url_discoverer = SitemapDiscovery(
                sitemap_url=SITEMAP_URL,
                base_url=BASE_URL,
                excluded_locales=EXCLUDED_LOCALES,
                excluded_extensions=EXCLUDED_EXTENSIONS
            )
        
        self.scraper = BatchScraper(verbose=True, delay=0.5, batch_size=20)
        
        self.processor = DocumentProcessor(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            api_key=settings.GEMINI_API_KEY,
            persist_directory=settings.DB_PATH
        )
    
    def run(self) -> dict:
        """
        Execute the complete ingestion pipeline.
        
        Returns:
            Dictionary with pipeline statistics
        """
        print("="*70)
        print(" WEB CONTENT INGESTION PIPELINE")
        print("="*70)
        print(f"Mode: {self.crawl_mode.upper()}")
        print(f"Target: {BASE_URL}")
        print(f"Vector DB: {settings.DB_PATH}\n")
        
        # Step 1: Discover URLs
        print("="*70)
        print("STEP 1: URL Discovery")
        print("="*70)
        
        urls = self.url_discoverer.discover()
        
        print(f"\n✓ Discovered {len(urls)} unique URLs\n")
        
        if not urls:
            print("✗ No URLs found. Aborting pipeline.\n")
            return {"status": "failed", "reason": "no_urls"}
        
        # Step 2: Scrape content
        print("="*70)
        print("STEP 2: Content Scraping")
        print("="*70)
        
        documents = self.scraper.scrape_urls(urls)
        
        print(f"\n✓ Successfully scraped {len(documents)}/{len(urls)} pages\n")
        
        if not documents:
            print("✗ No content scraped. Aborting pipeline.\n")
            return {"status": "failed", "reason": "no_content"}
        
        # Step 3: Process and store
        print("="*70)
        print("STEP 3: Document Processing & Storage")
        print("="*70)
        
        stats = self.processor.process_and_store(documents)
        
        # Final summary
        print("\n" + "="*70)
        print(" INGESTION COMPLETE ✓")
        print("="*70)
        print(f"URLs Discovered:     {len(urls)}")
        print(f"Pages Scraped:       {len(documents)}")
        print(f"Documents Chunked:   {stats['total_chunks']}")
        print(f"Vector Store:        {settings.DB_PATH}")
        print(f"Average Chunk Size:  {stats['avg_chunk_size']} chars")
        print("="*70 + "\n")
        
        return {
            "status": "success",
            "urls_discovered": len(urls),
            "pages_scraped": len(documents),
            "chunks_created": stats['total_chunks'],
            "vector_store_path": settings.DB_PATH
        }


def run_ingestion(crawl_mode: str = "full") -> dict:
    """
    Main entry point for the ingestion pipeline.
    
    Args:
        crawl_mode: "full" for complete website crawl, "sitemap" for sitemap only
    
    Returns:
        Dictionary with pipeline execution results
    """
    # Validate prerequisites
    if not settings.GEMINI_API_KEY:
        print("✗ ERROR: GEMINI_API_KEY not found in environment variables")
        print("  Please add it to your .env file\n")
        return {"status": "failed", "reason": "missing_api_key"}
    
    # Ensure data directory exists
    os.makedirs(os.path.dirname(settings.DB_PATH), exist_ok=True)
    
    # Execute pipeline
    try:
        pipeline = IngestionPipeline(crawl_mode=crawl_mode)
        return pipeline.run()
    
    except KeyboardInterrupt:
        print("\n\n✗ Pipeline interrupted by user\n")
        return {"status": "interrupted"}
    
    except Exception as e:
        print(f"\n✗ Pipeline failed with error: {e}\n")
        return {"status": "failed", "error": str(e)}


def main():
    """CLI entry point with argument parsing."""
    crawl_mode = "full"
    
    if len(sys.argv) > 1:
        if "--sitemap" in sys.argv:
            crawl_mode = "sitemap"
        elif "--help" in sys.argv or "-h" in sys.argv:
            print("Usage: python -m ingestion.vectorizer [OPTIONS]")
            print("\nOptions:")
            print("  --sitemap    Use sitemap only (faster, may miss pages)")
            print("  --help, -h   Show this help message")
            print("\nDefault: Full website crawl with link discovery")
            return
    
    run_ingestion(crawl_mode)


if __name__ == "__main__":
    main()
