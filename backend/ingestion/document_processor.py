"""
Document processing module for text chunking and embedding.

Handles:
- Text splitting into chunks
- Vector embedding generation
- Vector store creation
"""

from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma


class DocumentChunker:
    """Splits documents into smaller chunks for embedding."""
    
    def __init__(self, chunk_size: int = 800, chunk_overlap: int = 120):
        """
        Initialize document chunker.
        
        Args:
            chunk_size: Size of each chunk in characters
            chunk_overlap: Overlap between chunks in characters
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into smaller chunks.
        
        Args:
            documents: List of documents to chunk
            
        Returns:
            List of chunked documents
        """
        return self.text_splitter.split_documents(documents)
    
    def get_stats(self, original_docs: List[Document], chunks: List[Document]) -> dict:
        """
        Get chunking statistics.
        
        Args:
            original_docs: Original documents before chunking
            chunks: Chunked documents
            
        Returns:
            Dictionary with chunking statistics
        """
        total_chars = sum(len(doc.page_content) for doc in original_docs)
        avg_chunk_size = sum(len(chunk.page_content) for chunk in chunks) / len(chunks) if chunks else 0
        
        return {
            "original_docs": len(original_docs),
            "total_chunks": len(chunks),
            "total_chars": total_chars,
            "avg_chunk_size": int(avg_chunk_size),
            "chunks_per_doc": len(chunks) / len(original_docs) if original_docs else 0
        }


class EmbeddingGenerator:
    """Generates vector embeddings using Gemini."""
    
    def __init__(self, api_key: str, model: str = "models/text-embedding-004"):
        """
        Initialize embedding generator.
        
        Args:
            api_key: Google Gemini API key
            model: Embedding model to use
        """
        self.api_key = api_key
        self.model = model
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model=model,
            google_api_key=api_key
        )
    
    def get_embeddings(self):
        """Get embeddings instance for vector store."""
        return self.embeddings


class VectorStoreManager:
    """Manages vector store creation and persistence."""
    
    def __init__(self, persist_directory: str):
        """
        Initialize vector store manager.
        
        Args:
            persist_directory: Directory to persist vector database
        """
        self.persist_directory = persist_directory
    
    def create_vector_store(
        self,
        documents: List[Document],
        embeddings: GoogleGenerativeAIEmbeddings
    ) -> Chroma:
        """
        Create and persist Chroma vector store.
        
        Args:
            documents: Documents to embed and store
            embeddings: Embeddings instance
            
        Returns:
            Chroma vector store instance
        """
        vector_store = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            persist_directory=self.persist_directory
        )
        
        return vector_store
    
    def load_vector_store(self, embeddings: GoogleGenerativeAIEmbeddings) -> Chroma:
        """
        Load existing vector store.
        
        Args:
            embeddings: Embeddings instance
            
        Returns:
            Loaded Chroma vector store instance
        """
        return Chroma(
            persist_directory=self.persist_directory,
            embedding_function=embeddings
        )


class DocumentProcessor:
    """High-level document processing pipeline."""
    
    def __init__(
        self,
        chunk_size: int = 800,
        chunk_overlap: int = 120,
        api_key: str = None,
        persist_directory: str = None
    ):
        """
        Initialize document processor.
        
        Args:
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
            api_key: Gemini API key
            persist_directory: Vector store directory
        """
        self.chunker = DocumentChunker(chunk_size, chunk_overlap)
        self.embedding_generator = EmbeddingGenerator(api_key) if api_key else None
        self.vector_store_manager = VectorStoreManager(persist_directory) if persist_directory else None
    
    def process_and_store(self, documents: List[Document]) -> dict:
        """
        Complete processing pipeline: chunk → embed → store.
        
        Args:
            documents: Documents to process
            
        Returns:
            Processing statistics
        """
        if not self.embedding_generator or not self.vector_store_manager:
            raise ValueError("API key and persist directory required")
        
        # Chunk documents
        print("Chunking documents...")
        chunks = self.chunker.chunk_documents(documents)
        stats = self.chunker.get_stats(documents, chunks)
        
        print(f"  ✓ Created {stats['total_chunks']} chunks from {stats['original_docs']} documents")
        print(f"  ✓ Average chunk size: {stats['avg_chunk_size']} characters")
        
        # Create vector store
        print("\nGenerating embeddings and creating vector store...")
        embeddings = self.embedding_generator.get_embeddings()
        self.vector_store_manager.create_vector_store(chunks, embeddings)
        
        print(f"  ✓ Vector store created at: {self.vector_store_manager.persist_directory}")
        
        return stats
