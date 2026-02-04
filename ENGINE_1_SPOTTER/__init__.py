"""
ENGINE 1: THE SPOTTER
=====================
Local Named Entity Recognition using Spacy

PURPOSE:
- Extract entity names from text (PERSON, LOCATION, ORGANIZATION)
- Fast, deterministic, no API calls needed
- Runs on CPU (<10ms per request)

USED BY:
- Feature 1: Contextual Story Engine (real-time extraction)

DATA FLOW:
  User types text
       │
       ▼
  ENGINE_1_SPOTTER/extractor.py
       │
       ▼
  Returns: {"entities": [{"text": "Elena", "type": "PERSON"}, ...]}
"""
