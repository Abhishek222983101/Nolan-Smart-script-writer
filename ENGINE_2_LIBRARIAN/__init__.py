"""
ENGINE 2: THE LIBRARIAN
=======================
Semantic Memory using ChromaDB + Sentence Transformers

PURPOSE:
- Store text chunks as vector embeddings
- Enable semantic search ("When did Sarah appear?")
- Provide long-term memory for the system

USED BY:
- Feature 5: Intelligent Recall & Navigation (RAG search)
- Feature 3: Continuity Validation (finding context from earlier chapters)

DATA FLOW:
  Text chunks
       │
       ▼
  ENGINE_2_LIBRARIAN/memory.py (store)
       │
       ▼
  ChromaDB (vector store)
       │
       ▼
  ENGINE_2_LIBRARIAN/search.py (retrieve)
       │
       ▼
  Returns: Relevant text chunks with similarity scores
"""
