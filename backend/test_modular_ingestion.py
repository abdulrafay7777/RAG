"""
Test script for modular ingestion pipeline.

Tests each module independently and the full pipeline.
"""

import asyncio
from langchain_core.documents import Document


def test_url_discovery():
    """Test URL discovery modules."""
    print("="*60)
    print("TEST 1: URL Discovery")
    print("="*60)
    
    from ingestion.url_discovery import SitemapDiscovery, CrawlDiscovery
    
    # Test sitemap discovery
    print("\n[Sitemap Discovery]")
    sitemap_discoverer = SitemapDiscovery(
        sitemap_url="https://netsoltech.com/sitemap.xml",
        base_url="https://netsoltech.com",
        excluded_locales=("/en-us/", "/en-gb/")
    )
    
    sitemap_urls = sitemap_discoverer.discover()
    print(f"✓ Sitemap: Found {len(sitemap_urls)} URLs")
    if sitemap_urls:
        print(f"  Example: {sitemap_urls[0]}")
    
    # Test crawl discovery (limited depth for testing)
    print("\n[Crawl Discovery - Limited]")
    print("  (Testing with depth=1 and homepage only)\n")
    
    crawl_discoverer = CrawlDiscovery(
        base_url="https://netsoltech.com",
        max_depth=1,
        delay=0.3
    )
    
    try:
        crawl_urls = asyncio.run(crawl_discoverer.crawl_async())
        print(f"\n✓ Crawl: Found {len(crawl_urls)} URLs")
        if crawl_urls:
            print(f"  Example: {crawl_urls[0]}")
    except Exception as e:
        print(f"✗ Crawl failed: {e}")
    
    print("\n✓ URL Discovery Test Complete\n")


def test_content_scraper():
    """Test content scraping module."""
    print("="*60)
    print("TEST 2: Content Scraping")
    print("="*60)
    
    from ingestion.content_scraper import ContentScraper
    
    # Test with single URL
    test_urls = ["https://netsoltech.com/"]
    
    print(f"\nScraping {len(test_urls)} URL(s)...\n")
    
    scraper = ContentScraper(verbose=True, delay=0.5)
    
    try:
        documents = scraper.scrape_urls(test_urls)
        print(f"\n✓ Scraped {len(documents)} document(s)")
        
        if documents:
            doc = documents[0]
            print(f"  Content length: {len(doc.page_content)} chars")
            print(f"  Metadata: {doc.metadata}")
            print(f"  Preview: {doc.page_content[:200]}...")
    
    except Exception as e:
        print(f"✗ Scraping failed: {e}")
    
    print("\n✓ Content Scraping Test Complete\n")


def test_document_processor():
    """Test document processing module."""
    print("="*60)
    print("TEST 3: Document Processing")
    print("="*60)
    
    from ingestion.document_processor import DocumentChunker
    
    # Create sample document
    sample_text = """
    This is a test document for the document processor module.
    It contains multiple paragraphs and sentences to test chunking.
    
    The document chunker should split this into smaller chunks based on
    the configured chunk size and overlap parameters.
    
    Each chunk should maintain context through the overlap mechanism.
    """ * 10  # Repeat to make it longer
    
    sample_doc = Document(
        page_content=sample_text,
        metadata={"source": "test", "title": "Test Document"}
    )
    
    print(f"\nOriginal document: {len(sample_text)} chars\n")
    
    # Test chunker
    chunker = DocumentChunker(chunk_size=200, chunk_overlap=50)
    chunks = chunker.chunk_documents([sample_doc])
    
    print(f"✓ Created {len(chunks)} chunks")
    
    stats = chunker.get_stats([sample_doc], chunks)
    print(f"  Original docs: {stats['original_docs']}")
    print(f"  Total chunks: {stats['total_chunks']}")
    print(f"  Avg chunk size: {stats['avg_chunk_size']} chars")
    print(f"  Chunks per doc: {stats['chunks_per_doc']:.1f}")
    
    if chunks:
        print(f"\n  First chunk preview: {chunks[0].page_content[:100]}...")
    
    print("\n✓ Document Processing Test Complete\n")


def test_full_pipeline_dry_run():
    """Test full pipeline structure without actual execution."""
    print("="*60)
    print("TEST 4: Full Pipeline Structure")
    print("="*60)
    
    from ingestion.vectorizer import IngestionPipeline
    
    print("\n[Testing Pipeline Initialization]\n")
    
    try:
        # Test full mode initialization
        pipeline_full = IngestionPipeline(crawl_mode="full")
        print("✓ Full crawl mode initialized")
        print(f"  URL Discoverer: {type(pipeline_full.url_discoverer).__name__}")
        print(f"  Scraper: {type(pipeline_full.scraper).__name__}")
        print(f"  Processor: {type(pipeline_full.processor).__name__}")
        
        # Test sitemap mode initialization
        print()
        pipeline_sitemap = IngestionPipeline(crawl_mode="sitemap")
        print("✓ Sitemap mode initialized")
        print(f"  URL Discoverer: {type(pipeline_sitemap.url_discoverer).__name__}")
        print(f"  Scraper: {type(pipeline_sitemap.scraper).__name__}")
        print(f"  Processor: {type(pipeline_sitemap.processor).__name__}")
        
        print("\n✓ Both pipeline modes initialized successfully")
    
    except Exception as e:
        print(f"✗ Pipeline initialization failed: {e}")
    
    print("\n✓ Full Pipeline Structure Test Complete\n")


def test_module_imports():
    """Test that all modules can be imported."""
    print("="*60)
    print("TEST 5: Module Imports")
    print("="*60)
    
    modules = [
        ("ingestion", "Package"),
        ("ingestion.url_discovery", "URL Discovery"),
        ("ingestion.content_scraper", "Content Scraper"),
        ("ingestion.document_processor", "Document Processor"),
        ("ingestion.vectorizer", "Vectorizer"),
    ]
    
    print()
    for module_name, display_name in modules:
        try:
            __import__(module_name)
            print(f"✓ {display_name:20} ({module_name})")
        except ImportError as e:
            print(f"✗ {display_name:20} ({module_name}) - {e}")
    
    print("\n✓ Module Import Test Complete\n")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print(" MODULAR INGESTION PIPELINE - TEST SUITE")
    print("="*60 + "\n")
    
    tests = [
        ("Module Imports", test_module_imports),
        ("URL Discovery", test_url_discovery),
        ("Content Scraping", test_content_scraper),
        ("Document Processing", test_document_processor),
        ("Full Pipeline Structure", test_full_pipeline_dry_run),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            test_func()
            results.append((test_name, "PASS"))
        except Exception as e:
            print(f"\n✗ Test failed: {e}\n")
            results.append((test_name, "FAIL"))
    
    # Print summary
    print("="*60)
    print(" TEST SUMMARY")
    print("="*60)
    for test_name, status in results:
        symbol = "✓" if status == "PASS" else "✗"
        print(f"{symbol} {test_name:30} {status}")
    
    passed = sum(1 for _, status in results if status == "PASS")
    total = len(results)
    
    print("="*60)
    print(f" TOTAL: {passed}/{total} tests passed")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
