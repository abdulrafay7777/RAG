"""Main pipeline orchestrator."""

import os
import asyncio
import nest_asyncio
from dotenv import load_dotenv
from config.settings import settings
from ingestion_lean import discovery, scraper, processor

nest_asyncio.apply()
load_dotenv()

EXCLUDED = ("/en-us/", "/en-gb/", "/de/", "/es/", "/id/", "/th/", "/fr/", "/ar/", 
            ".pdf", ".jpg", ".png", ".css", ".js", ".zip")


def run_ingestion(mode: str = "full") -> dict:
    """Run complete ingestion pipeline."""
    if not settings.GEMINI_API_KEY:
        return {"error": "Missing GEMINI_API_KEY"}
    
    os.makedirs(os.path.dirname(settings.DB_PATH), exist_ok=True)
    
    # Step 1: Discover URLs
    print("=== URL Discovery ===")
    if mode == "sitemap":
        urls = discovery.fetch_sitemap(
            "https://netsoltech.com/sitemap.xml",
            "netsoltech.com",
            EXCLUDED
        )
    else:
        urls = asyncio.run(discovery.crawl_website(
            "https://netsoltech.com",
            max_depth=3,
            excluded=EXCLUDED
        ))
    
    print(f"Found {len(urls)} URLs\n")
    
    # Step 2: Scrape
    print("=== Scraping ===")
    docs = asyncio.run(scraper.scrape_urls(urls))
    print(f"Scraped {len(docs)} pages\n")
    
    # Step 3: Process and store
    print("=== Processing ===")
    stats = processor.process_and_store(docs, settings.GEMINI_API_KEY, settings.DB_PATH)
    print(f"Created {stats['chunks']} chunks from {stats['documents']} documents")
    print(f"Stored at: {settings.DB_PATH}\n")
    
    return stats


if __name__ == "__main__":
    run_ingestion()
