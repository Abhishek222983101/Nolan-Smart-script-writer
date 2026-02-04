"""
ENGINE 2: LIBRARIAN - Semantic Memory
======================================

This module stores text as vector embeddings for semantic search.
Uses ChromaDB for storage and Sentence-Transformers for embeddings.

USAGE:
    from ENGINE_2_LIBRARIAN.memory import LibrarianMemory
    
    memory = LibrarianMemory()
    memory.store("Chapter 1", "Elena's green eyes scanned the room...")
    results = memory.search("What color are Elena's eyes?")
"""

import os
from typing import Dict, List, Any, Optional
from datetime import datetime

# Try to load dependencies, fall back gracefully
try:
    import chromadb
    from chromadb.config import Settings
    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False
    print("WARNING: ChromaDB not installed. Using mock memory.")

try:
    from sentence_transformers import SentenceTransformer
    HAS_EMBEDDINGS = True
except ImportError:
    HAS_EMBEDDINGS = False
    print("WARNING: sentence-transformers not installed. Using mock embeddings.")


class LibrarianMemory:
    """
    Semantic memory system using ChromaDB.
    Stores text chunks and enables similarity search.
    """
    
    def __init__(
        self, 
        collection_name: str = "nolan_story",
        persist_directory: str = "./chroma_db",
        embedding_model: str = "all-MiniLM-L6-v2"
    ):
        """
        Initialize the memory system.
        
        Args:
            collection_name: Name for the ChromaDB collection
            persist_directory: Where to store the database
            embedding_model: Sentence-transformer model to use
        """
        self.collection_name = collection_name
        self.persist_directory = persist_directory
        self.embedding_model_name = embedding_model
        
        self.client = None
        self.collection = None
        self.embedder = None
        
        self._initialize()
    
    def _initialize(self):
        """Set up ChromaDB and embedding model."""
        # Initialize ChromaDB
        if HAS_CHROMA:
            try:
                self.client = chromadb.Client(Settings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory=self.persist_directory,
                    anonymized_telemetry=False
                ))
                self.collection = self.client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"description": "NOLAN story memory"}
                )
                print(f"ChromaDB initialized: {self.collection_name}")
            except Exception as e:
                print(f"ChromaDB initialization failed: {e}")
                self.client = None
        
        # Initialize embedding model
        if HAS_EMBEDDINGS:
            try:
                self.embedder = SentenceTransformer(self.embedding_model_name)
                print(f"Embedding model loaded: {self.embedding_model_name}")
            except Exception as e:
                print(f"Embedding model failed to load: {e}")
                self.embedder = None
    
    def store(
        self, 
        source: str, 
        text: str, 
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: int = 500,
        overlap: int = 50
    ) -> int:
        """
        Store text in memory with chunking.
        
        Args:
            source: Identifier (e.g., "Chapter 1", "Scene 5")
            text: The text content to store
            metadata: Additional metadata to attach
            chunk_size: Maximum characters per chunk
            overlap: Overlap between chunks for context
            
        Returns:
            Number of chunks stored
        """
        if not HAS_CHROMA or self.collection is None:
            return self._mock_store(source, text)
        
        # Chunk the text
        chunks = self._chunk_text(text, chunk_size, overlap)
        
        # Prepare data for ChromaDB
        ids = []
        documents = []
        metadatas = []
        
        base_metadata = metadata or {}
        base_metadata["source"] = source
        base_metadata["stored_at"] = datetime.now().isoformat()
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{source}_chunk_{i}_{hash(chunk) % 10000}"
            ids.append(chunk_id)
            documents.append(chunk)
            
            chunk_metadata = base_metadata.copy()
            chunk_metadata["chunk_index"] = i
            chunk_metadata["total_chunks"] = len(chunks)
            metadatas.append(chunk_metadata)
        
        # Store in ChromaDB
        self.collection.add(
            ids=ids,
            documents=documents,
            metadatas=metadatas
        )
        
        print(f"Stored {len(chunks)} chunks from '{source}'")
        return len(chunks)
    
    def search(
        self, 
        query: str, 
        n_results: int = 5,
        filter_source: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for semantically similar text.
        
        Args:
            query: The search query (natural language)
            n_results: Maximum number of results
            filter_source: Optionally filter by source
            
        Returns:
            List of matching chunks with metadata and similarity scores
        """
        if not HAS_CHROMA or self.collection is None:
            return self._mock_search(query)
        
        # Build filter if needed
        where_filter = None
        if filter_source:
            where_filter = {"source": filter_source}
        
        # Query ChromaDB
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where=where_filter
        )
        
        # Format results
        formatted = []
        if results and results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                formatted.append({
                    "text": doc,
                    "source": results['metadatas'][0][i].get('source', 'unknown'),
                    "chunk_index": results['metadatas'][0][i].get('chunk_index', 0),
                    "distance": results['distances'][0][i] if results.get('distances') else None,
                    "metadata": results['metadatas'][0][i]
                })
        
        return formatted
    
    def get_embedding(self, text: str) -> List[float]:
        """
        Get the embedding vector for a piece of text.
        
        Args:
            text: Text to embed
            
        Returns:
            384-dimensional embedding vector (for MiniLM)
        """
        if not HAS_EMBEDDINGS or self.embedder is None:
            # Return mock embedding (random but deterministic)
            import hashlib
            hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
            return [(hash_val >> i & 0xFF) / 255.0 for i in range(384)]
        
        embedding = self.embedder.encode(text)
        return embedding.tolist()
    
    def _chunk_text(
        self, 
        text: str, 
        chunk_size: int, 
        overlap: int
    ) -> List[str]:
        """Split text into overlapping chunks."""
        chunks = []
        
        # Try to split on sentence boundaries
        sentences = text.replace('\n', ' ').split('. ')
        
        current_chunk = ""
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Add period back
            if not sentence.endswith('.'):
                sentence += '.'
            
            if len(current_chunk) + len(sentence) < chunk_size:
                current_chunk += " " + sentence
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
        
        # Don't forget the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def clear(self):
        """Clear all stored memory."""
        if HAS_CHROMA and self.client:
            self.client.delete_collection(self.collection_name)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                metadata={"description": "NOLAN story memory"}
            )
            print("Memory cleared")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about stored memory."""
        if not HAS_CHROMA or self.collection is None:
            return {"available": False, "count": 0}
        
        count = self.collection.count()
        return {
            "available": True,
            "collection": self.collection_name,
            "chunk_count": count,
            "embedding_model": self.embedding_model_name
        }
    
    # Mock implementations for when dependencies aren't available
    _mock_storage: Dict[str, List[str]] = {}
    
    def _mock_store(self, source: str, text: str) -> int:
        """Mock storage when ChromaDB isn't available."""
        chunks = self._chunk_text(text, 500, 50)
        self._mock_storage[source] = chunks
        print(f"[MOCK] Stored {len(chunks)} chunks from '{source}'")
        return len(chunks)
    
    def _mock_search(self, query: str) -> List[Dict[str, Any]]:
        """Mock search using simple keyword matching."""
        results = []
        query_lower = query.lower()
        
        for source, chunks in self._mock_storage.items():
            for i, chunk in enumerate(chunks):
                # Simple keyword matching
                if any(word in chunk.lower() for word in query_lower.split()):
                    results.append({
                        "text": chunk,
                        "source": source,
                        "chunk_index": i,
                        "distance": 0.5,  # Fake distance
                        "metadata": {"source": source},
                        "_mock": True
                    })
        
        return results[:5]  # Return top 5
    
    def is_available(self) -> bool:
        """Check if the memory system is fully operational."""
        return HAS_CHROMA and HAS_EMBEDDINGS and self.collection is not None


# Singleton instance
_memory_instance: Optional[LibrarianMemory] = None

def get_memory() -> LibrarianMemory:
    """Get or create the singleton LibrarianMemory instance."""
    global _memory_instance
    if _memory_instance is None:
        _memory_instance = LibrarianMemory()
    return _memory_instance


# Quick test
if __name__ == "__main__":
    memory = LibrarianMemory()
    
    print("\n" + "="*50)
    print("ENGINE 2 TEST: The Librarian")
    print("="*50)
    
    # Store some test content
    test_content = """
    Captain Elena Vasquez stood on the bridge of the starship Horizon, 
    her piercing green eyes fixed on the viewport. At forty-two, she had 
    commanded vessels for fifteen years. Dr. Marcus Chen, the young physicist,
    adjusted his wire-rimmed glasses. Sarah Webb, the linguist with red hair
    and blue eyes, worked on translating the alien message.
    """
    
    memory.store("Chapter 1", test_content)
    
    # Search
    print("\nSearching for: 'What color are Elena's eyes?'")
    results = memory.search("What color are Elena's eyes?")
    
    for r in results:
        print(f"\n[{r['source']}] (distance: {r.get('distance', 'N/A')})")
        print(f"  {r['text'][:100]}...")
    
    # Stats
    print(f"\nMemory stats: {memory.get_stats()}")
