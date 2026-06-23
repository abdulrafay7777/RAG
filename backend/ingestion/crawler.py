"""
Web crawler module using Crawl4AI for scraping websites.
"""
import asyncio
from typing import List, Dict, Any
from crawl4ai import AsyncWebCrawler
from langchain_core.documents import Document


async def crawl_url(url: str, verbose: bool = False) -> Document | None:
    """
    Crawl a single URL and return a LangChain Document.
    
    Args:
        url: The URL to crawl
        verbose: Whether to print verbose output
        
    Returns:
        Document object if successful, None otherwise
    """
    async with AsyncWebCrawler(verbose=verbose) as crawler:
        try:
            result = await crawler.arun(url=url)
            
            if result.success and result.markdown:
                return Document(
                    page_content=result.markdown.strip(),
                    metadata={
                        "source": url,
                        "title": getattr(result, "title", ""),
                    }
                )
            return None
            
        except Exception as e:
            print(f"Error crawling {url}: {e}")
            return None


async def crawl_urls(urls: List[str], verbose: bool = False) -> List[Document]:
    """
    Crawl multiple URLs concurrently and return LangChain Documents.
    
    Args:
        urls: List of URLs to crawl
        verbose: Whether to print verbose output
        
    Returns:
        List of Document objects
    """
    documents = []
    
    async with AsyncWebCrawler(verbose=verbose) as crawler:
        for i, url in enumerate(urls, 1):
            try:
                if verbose:
                    print(f"[{i}/{len(urls)}] Crawling: {url}")
                    
                result = await crawler.arun(url=url)
                
                if result.success and result.markdown:
                    documents.append(Document(
                        page_content=result.markdown.strip(),
                        metadata={
                            "source": url,
                            "title": getattr(result, "title", ""),
                        }
                    ))
                elif verbose:
                    print(f"  Warning: No content returned for {url}")
                    
            except Exception as e:
                print(f"  Error crawling {url}: {e}")
    
    return documents


def crawl_single_url_sync(url: str, verbose: bool = False) -> Document | None:
    """
    Synchronous wrapper for crawling a single URL.
    
    Args:
        url: The URL to crawl
        verbose: Whether to print verbose output
        
    Returns:
        Document object if successful, None otherwise
    """
    return asyncio.run(crawl_url(url, verbose))


def crawl_urls_sync(urls: List[str], verbose: bool = False) -> List[Document]:
    """
    Synchronous wrapper for crawling multiple URLs.
    
    Args:
        urls: List of URLs to crawl
        verbose: Whether to print verbose output
        
    Returns:
        List of Document objects
    """
    return asyncio.run(crawl_urls(urls, verbose))
