import os
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from config.settings import settings

def verify() -> None:
    """
    Loads the persistent Chroma vector database and prints 
    statistical metrics and sample scraped content.
    """
    print(f"Loading Chroma DB from {settings.DB_PATH}...\n")
    
    # Initialize the exact embedding function used during ingestion
    gemini_embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-2",
        google_api_key=settings.GEMINI_API_KEY
    )
    
    # Connect to the local vector database instance
    db = Chroma(persist_directory=settings.DB_PATH, embedding_function=gemini_embeddings)
    
    # .get() fetches all stored documents and their associated metadata dictionaries
    data = db.get()
    
    documents = data.get('documents', [])
    metadatas = data.get('metadatas', [])
    
    total_docs = len(documents)
    print(f"Total embedded chunks in DB: {total_docs}")
    
    if total_docs > 0:
        print("\n--- SAMPLE METADATA (Sources) ---")
        
        # Extract unique sources gracefully handling potential missing/None metadata
        sources = set()
        for meta in metadatas:
            if meta and isinstance(meta, dict):
                sources.add(meta.get('source', 'Unknown Source'))
                
        print(f"Total unique URLs scraped: {len(sources)}")
        print("\nFirst 10 unique URLs found in DB:")
        for source in list(sources)[:10]:
            print(f" - {source}")
            
        print("\n--- SAMPLE CONTENT (First chunk) ---")
        first_meta = metadatas[0] if metadatas and len(metadatas) > 0 else {}
        print(f"Source: {first_meta.get('source', 'Unknown')}")
        print("-" * 50)
        
        # Print a snippet of the first chunk to verify textual clarity
        first_chunk = documents[0]
        print(f"{first_chunk[:800]}..." if len(first_chunk) > 800 else first_chunk)
        print("-" * 50)

if __name__ == "__main__":
    verify()
