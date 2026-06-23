"""
Content scraping module using Crawl4AI.

Handles:
- Web page scraping
- Content extraction
- Document creation with metadata
"""

import asyncio
from typing import List

from crawl4ai import AsyncWebCrawler
from langchain_core.documents import Document


class ContentScraper:
    """Scrapes web content and converts to LangChain Documents."""
    
    def __init__(self, verbose: bool = True, delay: float = 0.5):
        """
        Initialize scraper.
        
        Args:
            verbose: Enable verbose logging
            delay: Delay between requests in seconds
        """
        self.verbose = verbose
        self.delay = delay
    
    async def scrape_url(self, crawler: AsyncWebCrawler, url: str) -> Document | None:
        """
        Scrape a single URL and return Document.
        
        Args:
            crawler: AsyncWebCrawler instance
            url: URL to scrape
            
        Returns:
            Document object or None if failed
        """
        try:
            result = await crawler.arun(url=url)
            
            if result.success and result.markdown:
                content = result.markdown.strip()
                
                if content:
                    return Document(
                        page_content=content,
                        metadata={
                            "source": url,
                            "title": getattr(result, "title", ""),
                            "status_code": getattr(result, "status_code", None),
                        }
                    )
            
            return None
            
        except Exception as e:
            raise Exception(f"Scraping failed: {e}")
    
    async def scrape_urls_async(self, urls: List[str]) -> List[Document]:
        """
        Scrape multiple URLs asynchronously.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of Document objects
        """
        documents = []
        total = len(urls)
        
        async with AsyncWebCrawler(verbose=False) as crawler:
            for i, url in enumerate(urls, 1):
                try:
                    if self.verbose:
                        print(f"[{i}/{total}] Scraping: {url}")
                    
                    doc = await self.scrape_url(crawler, url)
                    
                    if doc:
                        documents.append(doc)
                        if self.verbose:
                            print(f"  ✓ Success ({len(doc.page_content)} chars)")
                    else:
                        if self.verbose:
                            print(f"  ⚠ No content")
                
                except Exception as e:
                    if self.verbose:
                        print(f"  ✗ Error: {e}")
                
                await asyncio.sleep(self.delay)
        
        return documents
    
    def scrape_urls(self, urls: List[str]) -> List[Document]:
        """
        Synchronous wrapper for scraping multiple URLs.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of Document objects
        """
        return asyncio.run(self.scrape_urls_async(urls))


class BatchScraper(ContentScraper):
    """Scraper with batch processing capabilities."""
    
    def __init__(self, verbose: bool = True, delay: float = 0.5, batch_size: int = 10):
        """
        Initialize batch scraper.
        
        Args:
            verbose: Enable verbose logging
            delay: Delay between requests in seconds
            batch_size: Number of URLs to process in each batch
        """
        super().__init__(verbose, delay)
        self.batch_size = batch_size
    
    async def scrape_batch_async(self, urls: List[str]) -> List[Document]:
        """
        Scrape URLs in batches to manage memory.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of Document objects
        """
        all_documents = []
        total_batches = (len(urls) + self.batch_size - 1) // self.batch_size
        
        for batch_num in range(total_batches):
            start_idx = batch_num * self.batch_size
            end_idx = min(start_idx + self.batch_size, len(urls))
            batch_urls = urls[start_idx:end_idx]
            
            print(f"\n--- Batch {batch_num + 1}/{total_batches} ---")
            
            batch_docs = await self.scrape_urls_async(batch_urls)
            all_documents.extend(batch_docs)
            
            print(f"Batch complete: {len(batch_docs)}/{len(batch_urls)} successful")
        
        return all_documents
    
    def scrape_urls(self, urls: List[str]) -> List[Document]:
        """
        Synchronous wrapper for batch scraping.
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of Document objects
        """
        return asyncio.run(self.scrape_batch_async(urls))
