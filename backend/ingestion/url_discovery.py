"""
URL discovery module for web crawling.

Handles:
- Sitemap parsing
- Full website crawling with link extraction
- URL validation and normalization
"""

import asyncio
from typing import List, Set
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen, Request
from xml.etree import ElementTree

from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler


class URLDiscovery:
    """Base class for URL discovery strategies."""
    
    def __init__(
        self,
        base_url: str,
        excluded_locales: tuple = (),
        excluded_extensions: tuple = ()
    ):
        self.base_url = base_url
        self.base_domain = urlparse(base_url).netloc
        self.excluded_locales = excluded_locales
        self.excluded_extensions = excluded_extensions
    
    def normalize_url(self, url: str) -> str:
        """Normalize URL by removing fragments and trailing slashes."""
        parsed = urlparse(url)
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}".rstrip('/')
        
        if parsed.path == '' or parsed.path == '/':
            normalized = f"{parsed.scheme}://{parsed.netloc}/"
        
        return normalized
    
    def is_valid_url(self, url: str) -> bool:
        """Check if URL should be crawled."""
        try:
            parsed = urlparse(url)
            
            # Must be same domain
            if parsed.netloc != self.base_domain:
                return False
            
            # Check excluded locales
            if any(locale in url for locale in self.excluded_locales):
                return False
            
            # Check excluded file extensions
            if any(url.lower().endswith(ext) for ext in self.excluded_extensions):
                return False
            
            # Must be http or https
            if parsed.scheme not in ['http', 'https']:
                return False
            
            return True
            
        except Exception:
            return False
    
    def discover(self) -> List[str]:
        """Discover URLs. To be implemented by subclasses."""
        raise NotImplementedError


class SitemapDiscovery(URLDiscovery):
    """Discover URLs from XML sitemap."""
    
    def __init__(
        self,
        sitemap_url: str,
        base_url: str,
        excluded_locales: tuple = (),
        excluded_extensions: tuple = (),
        user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    ):
        super().__init__(base_url, excluded_locales, excluded_extensions)
        self.sitemap_url = sitemap_url
        self.user_agent = user_agent
        self.namespace = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    
    def discover(self) -> List[str]:
        """Parse sitemap and return filtered list of URLs."""
        try:
            print(f"Fetching sitemap: {self.sitemap_url}")
            
            request = Request(self.sitemap_url, headers={"User-Agent": self.user_agent})
            
            with urlopen(request) as response:
                tree = ElementTree.parse(response)
            
            root = tree.getroot()
            urls = []
            
            for url_elem in root.findall("sm:url", self.namespace):
                loc = url_elem.findtext("sm:loc", namespaces=self.namespace)
                
                if loc and self.is_valid_url(loc):
                    urls.append(self.normalize_url(loc))
            
            return urls
            
        except Exception as e:
            print(f"✗ Error parsing sitemap: {e}")
            return []


class CrawlDiscovery(URLDiscovery):
    """Discover URLs by crawling website and extracting links."""
    
    def __init__(
        self,
        base_url: str,
        excluded_locales: tuple = (),
        excluded_extensions: tuple = (),
        max_depth: int = 3,
        delay: float = 0.5
    ):
        super().__init__(base_url, excluded_locales, excluded_extensions)
        self.max_depth = max_depth
        self.delay = delay
        self.visited_urls: Set[str] = set()
        self.discovered_urls: Set[str] = set()
    
    def extract_links(self, html: str, current_url: str) -> Set[str]:
        """Extract all valid links from HTML content."""
        links = set()
        
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            for anchor in soup.find_all('a', href=True):
                href = anchor['href']
                
                # Convert relative URLs to absolute
                absolute_url = urljoin(current_url, href)
                
                # Normalize and validate
                normalized_url = self.normalize_url(absolute_url)
                
                if self.is_valid_url(normalized_url):
                    links.add(normalized_url)
        
        except Exception as e:
            print(f"  ⚠ Error extracting links: {e}")
        
        return links
    
    async def crawl_async(self, start_url: str = None) -> List[str]:
        """
        Crawl website starting from base URL and discover all internal links.
        
        Returns:
            List of discovered URLs
        """
        if start_url is None:
            start_url = self.base_url
        
        start_url = self.normalize_url(start_url)
        to_visit = [(start_url, 0)]  # (url, depth)
        self.discovered_urls.add(start_url)
        
        print(f"Starting crawl from: {start_url}")
        print(f"Max depth: {self.max_depth}\n")
        
        async with AsyncWebCrawler(verbose=False) as crawler:
            while to_visit:
                current_url, depth = to_visit.pop(0)
                
                if current_url in self.visited_urls:
                    continue
                
                if depth > self.max_depth:
                    continue
                
                self.visited_urls.add(current_url)
                
                try:
                    print(f"[Depth {depth}] Discovering: {current_url}")
                    
                    result = await crawler.arun(url=current_url)
                    
                    if result.success and result.html:
                        new_links = self.extract_links(result.html, current_url)
                        
                        for link in new_links:
                            if link not in self.discovered_urls:
                                self.discovered_urls.add(link)
                                to_visit.append((link, depth + 1))
                        
                        print(f"  ✓ Found {len(new_links)} links | Total: {len(self.discovered_urls)}")
                    else:
                        print(f"  ⚠ Failed to fetch")
                
                except Exception as e:
                    print(f"  ✗ Error: {e}")
                
                await asyncio.sleep(self.delay)
        
        return sorted(list(self.discovered_urls))
    
    def discover(self) -> List[str]:
        """Synchronous wrapper for crawling."""
        return asyncio.run(self.crawl_async())
