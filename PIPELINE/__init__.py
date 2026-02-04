"""
PIPELINE: The Brain
===================
Orchestrates all 3 engines to process text.

THIS IS THE MAIN ENTRY POINT FOR TEXT PROCESSING.

FLOW:
  User Input
       │
       ▼
  ┌─────────────────────────────────────────┐
  │  PIPELINE/orchestrator.py               │
  │                                         │
  │  1. ENGINE_1 (Spacy) → Get entities     │
  │  2. ENGINE_2 (Chroma) → Store/search    │
  │  3. ENGINE_3 (NetworkX) → Update graph  │
  │  4. ENGINE_3 (LLM) → Check continuity   │
  │  5. SIDECAR (optional) → Tension score  │
  │                                         │
  └─────────────────────────────────────────┘
       │
       ▼
  Returns: {
    "entities": [...],
    "graph_data": {...},
    "contradictions": [...],
    "tension_score": 0.5
  }
"""
