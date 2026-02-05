"""
PIPELINE: Orchestrator
======================

This is the brain that connects all 3 engines.
Call this from the API layer to process text.

USAGE:
    from PIPELINE.orchestrator import NolanPipeline
    
    pipeline = NolanPipeline()
    result = pipeline.process_text("Elena walked into the room...")
"""

import os
import sys
from typing import Dict, Any, List, Optional

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ENGINE_1_SPOTTER.extractor import SpotterEngine, get_spotter
from ENGINE_2_LIBRARIAN.memory import LibrarianMemory, get_memory
from ENGINE_3_DETECTIVE.graph import KnowledgeGraph, get_graph
from ENGINE_3_DETECTIVE.continuity import ContinuityChecker, get_checker
from ENGINE_3_DETECTIVE.llm_client import LLMClient, get_llm


class NolanPipeline:
    """
    Main pipeline orchestrating all engines.
    """
    
    def __init__(
        self,
        use_spacy: bool = True,
        use_memory: bool = True,
        use_llm: bool = True
    ):
        """
        Initialize the pipeline.
        
        Args:
            use_spacy: Whether to use Spacy for NER (Engine 1)
            use_memory: Whether to use ChromaDB (Engine 2)
            use_llm: Whether to use LLM for extraction/reasoning (Engine 3)
        """
        self.use_spacy = use_spacy
        self.use_memory = use_memory
        self.use_llm = use_llm
        
        # Initialize engines (lazy load singletons)
        self.spotter: Optional[SpotterEngine] = None
        self.memory: Optional[LibrarianMemory] = None
        self.graph: KnowledgeGraph = get_graph()
        self.checker: ContinuityChecker = get_checker()
        self.llm: Optional[LLMClient] = None
        
        # Connect checker to graph
        self.checker.set_graph(self.graph)
        
        # Tension model (optional sidecar)
        self.tension_model = None
        self._try_load_tension_model()
    
    def _try_load_tension_model(self):
        """Try to load the tension model if available."""
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "SIDECAR_TENSION", "model"
        )
        
        if os.path.exists(model_path):
            try:
                from SIDECAR_TENSION.predictor import TensionPredictor
                self.tension_model = TensionPredictor(model_path)
                print("Tension model loaded")
            except Exception as e:
                print(f"Could not load tension model: {e}")
    
    def _get_spotter(self) -> SpotterEngine:
        """Lazy load spotter."""
        if self.spotter is None:
            self.spotter = get_spotter()
        return self.spotter
    
    def _get_memory(self) -> LibrarianMemory:
        """Lazy load memory."""
        if self.memory is None:
            self.memory = get_memory()
        return self.memory
    
    def _get_llm(self) -> LLMClient:
        """Lazy load LLM client."""
        if self.llm is None:
            self.llm = get_llm()
        return self.llm
    
    def process_text(
        self,
        text: str,
        chapter_number: Optional[int] = None,
        chapter_title: Optional[str] = None,
        store_in_memory: bool = True
    ) -> Dict[str, Any]:
        """
        Process text through all engines.
        
        This is the main entry point for the pipeline.
        
        Args:
            text: The story text to process
            chapter_number: Optional chapter number
            chapter_title: Optional chapter title
            store_in_memory: Whether to store in ChromaDB
            
        Returns:
            Dictionary with:
            - entities: Extracted entities
            - graph_data: Updated graph for visualization
            - contradictions: List of continuity errors
            - tension_score: Optional tension score (if model loaded)
            - stats: Processing statistics
        """
        result = {
            "entities": {},
            "graph_data": {"nodes": [], "links": []},
            "contradictions": [],
            "tension_score": None,
            "stats": {
                "spacy_used": False,
                "llm_used": False,
                "memory_used": False
            }
        }
        
        chapter_info = ""
        if chapter_number:
            chapter_info = f"Chapter {chapter_number}"
        if chapter_title:
            chapter_info += f": {chapter_title}"
        
        # ==================== ENGINE 1: SPOTTER ====================
        # Fast local NER for immediate entity detection
        spacy_entities = None
        if self.use_spacy:
            try:
                spotter = self._get_spotter()
                spacy_entities = spotter.extract(text)
                result["stats"]["spacy_used"] = spotter.is_available()
                print(f"DEBUG Spacy: Found {len(spacy_entities.get('characters', []))} characters, {len(spacy_entities.get('locations', []))} locations")
            except Exception as e:
                print(f"Engine 1 (Spacy) error: {e}")
        
        # ==================== ENGINE 3: LLM EXTRACTION ====================
        # Detailed extraction with context understanding
        llm_entities = None
        if self.use_llm:
            try:
                llm = self._get_llm()
                if llm.is_available():
                    llm_entities = llm.extract_entities(text, chapter_info)
                    result["stats"]["llm_used"] = True
                    print(f"DEBUG LLM: Extracted {len(llm_entities.get('characters', []))} characters")
            except Exception as e:
                print(f"Engine 3 (LLM) extraction error: {e}")
        
        # Merge entities (prefer LLM, fall back to Spacy with trait extraction)
        if llm_entities and llm_entities.get("characters"):
            result["entities"] = llm_entities
            print("DEBUG: Using LLM entities")
        elif spacy_entities:
            # Use enhanced extraction with trait detection
            spotter = self._get_spotter()
            enhanced = spotter.extract_with_traits(text)
            
            # Convert to standard format with extracted traits
            result["entities"] = {
                "characters": enhanced.get("characters_with_traits", [
                    {"name": name, "physical_traits": {}, "status": "alive"}
                    for name in spacy_entities.get("characters", [])
                ]),
                "locations": [
                    {"name": name, "type": "unknown"}
                    for name in spacy_entities.get("locations", [])
                ],
                "objects": [],
                "events": [],
                "timeline": []
            }
            
            # Log what traits were found
            for char in result["entities"]["characters"]:
                traits = char.get("physical_traits", {})
                if traits:
                    print(f"DEBUG: Found traits for {char['name']}: {traits}")
            
            print(f"DEBUG: Using Spacy entities with trait extraction - {len(result['entities']['characters'])} characters")
        
        # ==================== ENGINE 3: GRAPH UPDATE ====================
        # Update knowledge graph with new entities
        self._update_graph(result["entities"])
        result["graph_data"] = self.graph.get_visualization_data()
        
        # ==================== ENGINE 3: CONTINUITY CHECK ====================
        # Check for contradictions
        contradictions = []
        
        # Rule-based checks
        rule_contradictions = self.checker.check_all(result["entities"])
        contradictions.extend(rule_contradictions)
        
        # Text-based checks (for eye color, etc.)
        text_contradictions = self.checker.check_text_for_contradictions(text)
        
        # Deduplicate
        existing_messages = {c["message"] for c in contradictions}
        for c in text_contradictions:
            if c["message"] not in existing_messages:
                contradictions.append(c)
        
        result["contradictions"] = contradictions
        
        # ==================== ENGINE 2: MEMORY ====================
        # Store in vector database for RAG
        if self.use_memory and store_in_memory:
            try:
                memory = self._get_memory()
                source = chapter_info or f"Text_{hash(text) % 10000}"
                memory.store(source, text, {"chapter": chapter_number})
                result["stats"]["memory_used"] = True
            except Exception as e:
                print(f"Engine 2 (Memory) error: {e}")
        
        # ==================== SIDECAR: TENSION ====================
        # Optional tension scoring
        if self.tension_model:
            try:
                result["tension_score"] = self.tension_model.predict(text)
            except Exception as e:
                print(f"Sidecar (Tension) error: {e}")
        
        return result
    
    def _update_graph(self, entities: Dict[str, Any]):
        """Update the knowledge graph with extracted entities."""
        # Add characters
        for char in entities.get("characters", []):
            name = char.get("name")
            if not name:
                continue
            
            self.graph.add_character(
                name=name,
                traits=char.get("physical_traits", {}),
                status=char.get("status", "alive"),
                first_appearance=char.get("first_appearance", "unknown")
            )
            
            # Add relationships
            for rel in char.get("relationships", []):
                target = rel.get("target")
                rel_type = rel.get("type", "knows")
                if target:
                    self.graph.add_relationship(name, target, rel_type)
        
        # Add locations
        for loc in entities.get("locations", []):
            name = loc.get("name")
            if name:
                self.graph.add_location(
                    name=name,
                    location_type=loc.get("type", "unknown"),
                    description=loc.get("description", "")
                )
        
        # Add objects
        for obj in entities.get("objects", []):
            name = obj.get("name")
            if name:
                self.graph.add_object(
                    name=name,
                    owner=obj.get("owner"),
                    location=obj.get("location"),
                    significance=obj.get("significance", "")
                )
    
    def query_memory(self, question: str) -> Dict[str, Any]:
        """
        Query the story memory (RAG).
        
        Args:
            question: Natural language question
            
        Returns:
            Answer with source references
        """
        if not self.use_memory:
            return {"answer": "Memory not enabled", "sources": []}
        
        try:
            memory = self._get_memory()
            results = memory.search(question, n_results=3)
            
            # Use LLM to synthesize answer
            if self.use_llm and results:
                llm = self._get_llm()
                context = "\n\n".join([r["text"] for r in results])
                
                prompt = f"""Based on these story excerpts, answer the question.

EXCERPTS:
{context}

QUESTION: {question}

Give a brief, specific answer with reference to where the information was found."""
                
                answer = llm.generate(prompt, "You are a helpful story assistant.")
                
                return {
                    "answer": answer,
                    "sources": [{"source": r["source"], "text": r["text"][:200]} for r in results]
                }
            else:
                return {
                    "answer": "Found relevant text but no LLM to synthesize answer",
                    "sources": [{"source": r["source"], "text": r["text"][:200]} for r in results]
                }
        except Exception as e:
            return {"answer": f"Error: {e}", "sources": []}
    
    def suggest_plot(self, recent_text: str = "") -> List[str]:
        """
        Get AI plot suggestions.
        
        Args:
            recent_text: Recent story text for context
            
        Returns:
            List of plot suggestions
        """
        if not self.use_llm:
            return ["Enable LLM for suggestions"]
        
        try:
            llm = self._get_llm()
            return llm.suggest_plot(self.graph.get_state(), recent_text)
        except Exception as e:
            return [f"Error: {e}"]
    
    def load_demo_story(self, demo_path: str) -> Dict[str, Any]:
        """
        Load the pre-seeded demo story.
        
        Args:
            demo_path: Path to demo_story.json
            
        Returns:
            Demo story data with graph
        """
        import json
        
        with open(demo_path, "r") as f:
            demo_data = json.load(f)
        
        # Load pre-extracted entities into graph
        self.graph.load_state(demo_data["extracted_entities"])
        
        # Store chapters in memory
        if self.use_memory:
            memory = self._get_memory()
            for chapter in demo_data.get("chapters", []):
                source = f"Chapter {chapter['number']}: {chapter['title']}"
                memory.store(source, chapter["content"])
        
        return {
            "title": demo_data.get("title"),
            "chapters": demo_data.get("chapters", []),
            "graph_data": self.graph.get_visualization_data(),
            "stats": self.graph.get_stats()
        }
    
    def reset(self):
        """Reset the pipeline state."""
        self.graph.reset()
        if self.memory:
            self.memory.clear()
    
    def get_status(self) -> Dict[str, Any]:
        """Get pipeline status for debugging."""
        return {
            "engines": {
                "spotter": self._get_spotter().is_available() if self.use_spacy else False,
                "memory": self._get_memory().is_available() if self.use_memory else False,
                "llm": self._get_llm().is_available() if self.use_llm else False,
                "tension": self.tension_model is not None
            },
            "graph": self.graph.get_stats(),
            "memory": self._get_memory().get_stats() if self.use_memory else {}
        }


# Singleton instance
_pipeline_instance: Optional[NolanPipeline] = None

def get_pipeline() -> NolanPipeline:
    """Get or create singleton NolanPipeline."""
    global _pipeline_instance
    if _pipeline_instance is None:
        _pipeline_instance = NolanPipeline()
    return _pipeline_instance


# Quick test
if __name__ == "__main__":
    print("\n" + "="*60)
    print("PIPELINE TEST: The Brain")
    print("="*60)
    
    pipeline = NolanPipeline()
    print(f"\nStatus: {pipeline.get_status()}")
    
    test_text = """
    Captain Elena Vasquez stood on the bridge of the starship Horizon, 
    her piercing green eyes fixed on the viewport. Dr. Marcus Chen, 
    the young physicist, adjusted his wire-rimmed glasses nervously.
    """
    
    print("\nProcessing test text...")
    result = pipeline.process_text(test_text, chapter_number=1, chapter_title="The Discovery")
    
    print(f"\nEntities: {len(result['entities'].get('characters', []))} characters")
    print(f"Graph: {len(result['graph_data']['nodes'])} nodes, {len(result['graph_data']['links'])} links")
    print(f"Contradictions: {len(result['contradictions'])}")
    print(f"Stats: {result['stats']}")
