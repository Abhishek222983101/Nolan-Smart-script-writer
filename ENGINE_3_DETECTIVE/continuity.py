"""
ENGINE 3: DETECTIVE - Continuity Checker
=========================================

This module detects contradictions in the story.
Uses rule-based checks (fast) + LLM (for complex cases).

MIGRATED FROM: backend/continuity.py

CONTRADICTION TYPES:
- PHYSICAL_CHANGE: Eye color, hair color changed
- RESURRECTION: Dead character appears alive
- TIMELINE_IMPOSSIBLE: Event order doesn't make sense
- LOCATION_IMPOSSIBLE: Character in two places at once
"""

from typing import Dict, Any, List, Optional
from .graph import KnowledgeGraph


class ContinuityChecker:
    """
    Detects story contradictions using rules and LLM.
    """
    
    # Attributes that should NEVER change
    IMMUTABLE_TRAITS = ["eye_color", "blood_type", "birth_date"]
    
    # Attributes that can change but should be flagged
    CHANGEABLE_TRAITS = ["hair_color", "height", "weight", "age"]
    
    def __init__(self, graph: Optional[KnowledgeGraph] = None):
        """
        Initialize the checker.
        
        Args:
            graph: The knowledge graph to check against
        """
        self.graph = graph
    
    def set_graph(self, graph: KnowledgeGraph):
        """Set the knowledge graph to check against."""
        self.graph = graph
    
    def check_character_traits(
        self, 
        name: str, 
        new_traits: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Check if new traits contradict existing ones.
        
        Args:
            name: Character name
            new_traits: New traits being added
            
        Returns:
            List of contradiction objects
        """
        if not self.graph:
            return []
        
        contradictions = []
        existing_char = self.graph.get_character(name)
        
        if not existing_char:
            return []  # New character, no contradictions possible
        
        existing_traits = existing_char.get("traits", {})
        
        for trait, new_value in new_traits.items():
            if not new_value:
                continue
            
            old_value = existing_traits.get(trait)
            
            if old_value and old_value != new_value:
                # Determine severity
                if trait in self.IMMUTABLE_TRAITS:
                    severity = "critical"
                elif trait in self.CHANGEABLE_TRAITS:
                    severity = "warning"
                else:
                    severity = "info"
                
                contradictions.append({
                    "type": "PHYSICAL_CHANGE",
                    "severity": severity,
                    "entity": name,
                    "attribute": trait,
                    "original_value": old_value,
                    "new_value": new_value,
                    "original_location": existing_char.get("first_appearance", "earlier"),
                    "new_location": "current text",
                    "message": f"{name}'s {trait} changed from '{old_value}' to '{new_value}'",
                    "suggestion": f"Consider using '{old_value}' instead, or update the earlier reference"
                })
        
        return contradictions
    
    def check_resurrection(
        self, 
        name: str, 
        new_status: str
    ) -> Optional[Dict[str, Any]]:
        """
        Check if a dead character is being resurrected.
        
        Args:
            name: Character name
            new_status: New status (alive, dead, etc.)
            
        Returns:
            Contradiction object if found, None otherwise
        """
        if not self.graph:
            return None
        
        existing_char = self.graph.get_character(name)
        
        if not existing_char:
            return None
        
        old_status = existing_char.get("status", "unknown")
        
        if old_status == "dead" and new_status == "alive":
            return {
                "type": "RESURRECTION",
                "severity": "critical",
                "entity": name,
                "attribute": "status",
                "original_value": "dead",
                "new_value": "alive",
                "original_location": existing_char.get("first_appearance", "earlier"),
                "new_location": "current text",
                "message": f"{name} was previously marked as dead but appears alive",
                "suggestion": "Is this a flashback? If not, revise the death scene or current appearance"
            }
        
        return None
    
    def check_all(
        self, 
        new_entities: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Run all rule-based checks on new entities.
        
        Args:
            new_entities: Newly extracted entities to check
            
        Returns:
            List of all contradictions found
        """
        all_contradictions = []
        
        # Check each character
        for char in new_entities.get("characters", []):
            name = char.get("name")
            if not name:
                continue
            
            # Check trait changes
            new_traits = char.get("physical_traits", {})
            trait_issues = self.check_character_traits(name, new_traits)
            all_contradictions.extend(trait_issues)
            
            # Check resurrection
            new_status = char.get("status")
            if new_status:
                resurrection = self.check_resurrection(name, new_status)
                if resurrection:
                    all_contradictions.append(resurrection)
        
        return all_contradictions
    
    def check_text_for_contradictions(
        self, 
        text: str,
        use_llm: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Check raw text for contradictions.
        This is a higher-level check that can use LLM.
        
        Args:
            text: The new text to check
            use_llm: Whether to use LLM for complex checks
            
        Returns:
            List of contradictions
        """
        contradictions = []
        
        if not self.graph:
            return []
        
        # Quick text-based checks (no NER needed)
        # Look for color mentions and cross-reference
        color_words = ["green", "blue", "brown", "black", "red", "gray", "grey", "hazel"]
        eye_patterns = ["eyes", "eye"]
        
        text_lower = text.lower()
        
        for char_name, char_data in self.graph.entities["characters"].items():
            # Check if character is mentioned
            if char_name.lower() not in text_lower and char_name.split()[0].lower() not in text_lower:
                continue
            
            existing_eye_color = char_data.get("traits", {}).get("eye_color")
            if not existing_eye_color:
                continue
            
            # Look for eye color mentions
            for color in color_words:
                if color == existing_eye_color:
                    continue
                
                for eye_word in eye_patterns:
                    # Simple pattern: "color eyes" or "eyes ... color"
                    pattern1 = f"{color} {eye_word}"
                    pattern2 = f"{eye_word} {color}"
                    
                    if pattern1 in text_lower or pattern2 in text_lower:
                        # Check if this is near the character's name
                        char_first_name = char_name.split()[0].lower()
                        
                        # Find positions
                        color_pos = text_lower.find(color)
                        name_pos = text_lower.find(char_first_name)
                        
                        # If color mention is within 100 chars of name
                        if abs(color_pos - name_pos) < 100:
                            contradictions.append({
                                "type": "PHYSICAL_CHANGE",
                                "severity": "critical",
                                "entity": char_name,
                                "attribute": "eye_color",
                                "original_value": existing_eye_color,
                                "new_value": color,
                                "original_location": char_data.get("first_appearance", "earlier"),
                                "new_location": "current text",
                                "message": f"{char_name}'s eye_color changed from '{existing_eye_color}' to '{color}'",
                                "suggestion": f"Consider using '{existing_eye_color}' instead, or update the earlier reference"
                            })
        
        return contradictions


# Singleton instance
_checker_instance: Optional[ContinuityChecker] = None

def get_checker() -> ContinuityChecker:
    """Get or create singleton ContinuityChecker."""
    global _checker_instance
    if _checker_instance is None:
        _checker_instance = ContinuityChecker()
    return _checker_instance


# Quick test
if __name__ == "__main__":
    from .graph import KnowledgeGraph
    
    print("\n" + "="*50)
    print("ENGINE 3 TEST: The Detective (Continuity)")
    print("="*50)
    
    # Set up test graph
    graph = KnowledgeGraph()
    graph.add_character("Elena Vasquez", {"eye_color": "green", "age": 42})
    
    checker = ContinuityChecker(graph)
    
    # Test trait change
    new_entities = {
        "characters": [
            {
                "name": "Elena Vasquez",
                "physical_traits": {"eye_color": "blue"}
            }
        ]
    }
    
    contradictions = checker.check_all(new_entities)
    
    print(f"\nContradictions found: {len(contradictions)}")
    for c in contradictions:
        print(f"\n  [{c['severity'].upper()}] {c['type']}")
        print(f"  {c['message']}")
        print(f"  Suggestion: {c['suggestion']}")
