"""URL discovery - sitemap and crawling."""

import asyncio
from typing import List, Set
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen, Request
from xml.etree import ElementTree
from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler


def fetch_sitemap(sitemap_url: str, base_domain: str, excluded: tuple) -> List[str]:
    """Parse sitemap and return URLs."""
    req = Request(sitemap_url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req) as response:
        tree = ElementTree.parse(response)
    
    urls = []
    for url_elem in tree.getroot().findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url"):
        loc = url_elem.findtext("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        if loc and base_domain in loc and not any(ex in loc for ex in excluded):
            urls.append(loc.rstrip('/'))
    return urls


async def crawl_website(base_url: str, max_depth: int, excluded: tuple) -> List[str]:
    """Crawl website and discover URLs."""
    base_domain = urlparse(base_url).netloc
    visited, discovered = set(), {base_url}
    to_visit = [(base_url, 0)]
    
    async with AsyncWebCrawler(verbose=False) as crawler:
        while to_visit:
            url, depth = to_visit.pop(0)
            if url in visited or depth > max_depth:
                continue
            
            visited.add(url)
            result = await crawler.arun(url=url)
            
            if result.success and result.html:
                soup = BeautifulSoup(result.html, 'html.parser')
                for a in soup.find_all('a', href=True):
                    link = urljoin(url, a['href']).split('#')[0].rstrip('/')
                    parsed = urlparse(link)
                    
                    if (parsed.netloc == base_domain and 
                        link not in discovered and
                        not any(ex in link for ex in excluded)):
                        discovered.add(link)
                        to_visit.append((link, depth + 1))
            
            await asyncio.sleep(0.3)
    
    return sorted(discovered)
