"""
ENGINE 3: THE DETECTIVE
=======================
Knowledge Graph + LLM Reasoning using NetworkX + Gemini/OpenAI

PURPOSE:
- Build and maintain the knowledge graph (characters, locations, relationships)
- Detect continuity errors (contradictions)
- Use LLM for complex reasoning when rules aren't enough

USED BY:
- Feature 2: Knowledge Graph Story Memory (visualization)
- Feature 3: Continuity Validation (error detection)
- Feature 4: AI Creative Assistant (suggestions)

DATA FLOW:
  Entities from Engine 1
       │
       ▼
  ENGINE_3_DETECTIVE/graph.py (update graph)
       │
       ▼
  ENGINE_3_DETECTIVE/continuity.py (check for errors)
       │
       ▼
  ENGINE_3_DETECTIVE/llm_client.py (complex reasoning)
       │
       ▼
  Returns: Updated graph + List of contradictions
"""
