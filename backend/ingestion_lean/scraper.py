"""Content scraping with Crawl4AI."""

import asyncio
from typing import List
from crawl4ai import AsyncWebCrawler
from langchain_core.documents import Document


async def scrape_urls(urls: List[str]) -> List[Document]:
    """Scrape URLs and return Documents."""
    documents = []
    
    async with AsyncWebCrawler(verbose=False) as crawler:
        for i, url in enumerate(urls, 1):
            try:
                print(f"[{i}/{len(urls)}] {url}")
                result = await crawler.arun(url=url)
                
                if result.success and result.markdown:
                    documents.append(Document(
                        page_content=result.markdown.strip(),
                        metadata={"source": url}
                    ))
            except Exception as e:
                print(f"  Error: {e}")
            
            await asyncio.sleep(0.5)
    
    return documents
