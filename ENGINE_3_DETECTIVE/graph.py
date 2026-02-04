"""
ENGINE 3: DETECTIVE - Knowledge Graph
======================================

This module manages the story knowledge graph using NetworkX.
It tracks characters, locations, objects, and their relationships.

MIGRATED FROM: backend/graph.py (original implementation)

USAGE:
    from ENGINE_3_DETECTIVE.graph import KnowledgeGraph
    
    graph = KnowledgeGraph()
    graph.add_character("Elena", {"eye_color": "green", "age": 42})
    graph.add_relationship("Elena", "Marcus", "colleague")
    data = graph.get_visualization_data()  # For react-force-graph-3d
"""

import networkx as nx
from typing import Dict, Any, List, Optional
import json


class KnowledgeGraph:
    """
    Knowledge graph for story entities using NetworkX.
    Provides data in format compatible with react-force-graph-3d.
    """
    
    # Node colors by type (for visualization)
    NODE_COLORS = {
        "character": "#4CAF50",  # Green
        "location": "#2196F3",   # Blue
        "object": "#FF9800",     # Orange
        "event": "#9C27B0",      # Purple
        "organization": "#E91E63" # Pink
    }
    
    # Node sizes by type
    NODE_SIZES = {
        "character": 15,
        "location": 12,
        "object": 8,
        "event": 10,
        "organization": 10
    }
    
    # Edge colors by relationship type
    EDGE_COLORS = {
        "family": "#E91E63",     # Pink for family
        "friend": "#4CAF50",     # Green
        "enemy": "#F44336",      # Red
        "colleague": "#9C27B0",  # Purple
        "romantic": "#E91E63",   # Pink
        "located_at": "#9E9E9E", # Gray
        "owns": "#FF9800",       # Orange
        "knows": "#9E9E9E",      # Gray (default)
    }
    
    def __init__(self):
        """Initialize an empty knowledge graph."""
        self.graph = nx.DiGraph()
        self.entities = {
            "characters": {},
            "locations": {},
            "objects": {},
            "events": [],
            "organizations": {}
        }
        self.timeline = []
    
    def reset(self):
        """Reset the graph to empty state."""
        self.graph = nx.DiGraph()
        self.entities = {
            "characters": {},
            "locations": {},
            "objects": {},
            "events": [],
            "organizations": {}
        }
        self.timeline = []
    
    # ==================== ADD ENTITIES ====================
    
    def add_character(
        self, 
        name: str, 
        traits: Optional[Dict[str, Any]] = None,
        status: str = "alive",
        first_appearance: str = "unknown"
    ) -> bool:
        """
        Add a character to the graph.
        
        Args:
            name: Character's name
            traits: Physical/personality traits (eye_color, age, etc.)
            status: alive, dead, unknown
            first_appearance: Where they first appeared
            
        Returns:
            True if new character, False if updated existing
        """
        is_new = name not in self.entities["characters"]
        
        if is_new:
            self.entities["characters"][name] = {
                "name": name,
                "traits": traits or {},
                "status": status,
                "first_appearance": first_appearance,
                "relationships": [],
                "last_location": None
            }
            self.graph.add_node(
                name,
                type="character",
                color=self.NODE_COLORS["character"],
                size=self.NODE_SIZES["character"],
                data=self.entities["characters"][name]
            )
        else:
            # Update existing character
            existing = self.entities["characters"][name]
            if traits:
                existing["traits"].update(traits)
            if status != "unknown":
                existing["status"] = status
            # Update node data
            self.graph.nodes[name]["data"] = existing
        
        return is_new
    
    def add_location(
        self, 
        name: str, 
        location_type: str = "unknown",
        description: str = ""
    ) -> bool:
        """Add a location to the graph."""
        is_new = name not in self.entities["locations"]
        
        if is_new:
            self.entities["locations"][name] = {
                "name": name,
                "type": location_type,
                "description": description,
                "characters_here": [],
                "events_here": []
            }
            self.graph.add_node(
                name,
                type="location",
                color=self.NODE_COLORS["location"],
                size=self.NODE_SIZES["location"],
                data=self.entities["locations"][name]
            )
        
        return is_new
    
    def add_object(
        self, 
        name: str, 
        owner: Optional[str] = None,
        location: Optional[str] = None,
        significance: str = ""
    ) -> bool:
        """Add an object to the graph."""
        is_new = name not in self.entities["objects"]
        
        if is_new:
            self.entities["objects"][name] = {
                "name": name,
                "owner": owner,
                "location": location,
                "significance": significance
            }
            self.graph.add_node(
                name,
                type="object",
                color=self.NODE_COLORS["object"],
                size=self.NODE_SIZES["object"],
                data=self.entities["objects"][name]
            )
            
            # Add ownership edge
            if owner and owner in self.entities["characters"]:
                self.add_relationship(owner, name, "owns")
        
        return is_new
    
    def add_event(
        self, 
        description: str,
        characters: List[str],
        location: Optional[str] = None,
        temporal_marker: str = "unknown"
    ):
        """Add an event to the timeline."""
        event = {
            "description": description,
            "characters": characters,
            "location": location,
            "temporal_marker": temporal_marker
        }
        self.entities["events"].append(event)
        self.timeline.append(description)
        
        # Add edges from characters to location
        if location and location in self.entities["locations"]:
            for char in characters:
                if char in self.entities["characters"]:
                    self.add_relationship(char, location, "was_at")
    
    # ==================== RELATIONSHIPS ====================
    
    def add_relationship(
        self, 
        source: str, 
        target: str, 
        relationship_type: str
    ):
        """
        Add a relationship (edge) between two entities.
        
        Args:
            source: Source entity name
            target: Target entity name
            relationship_type: Type of relationship
        """
        if not self.graph.has_node(source) or not self.graph.has_node(target):
            return  # Can't create edge without nodes
        
        # Determine edge color
        color = self.EDGE_COLORS.get(relationship_type, self.EDGE_COLORS["knows"])
        
        # Family relationships use same color
        if relationship_type in ("father", "mother", "child", "sibling", "daughter", "son"):
            color = self.EDGE_COLORS["family"]
        
        self.graph.add_edge(
            source, target,
            type=relationship_type,
            label=relationship_type,
            color=color
        )
        
        # Track in character data
        if source in self.entities["characters"]:
            rels = self.entities["characters"][source]["relationships"]
            if not any(r["target"] == target for r in rels):
                rels.append({"target": target, "type": relationship_type})
    
    def update_character_location(self, character: str, location: str):
        """Update where a character currently is."""
        if character in self.entities["characters"]:
            self.entities["characters"][character]["last_location"] = location
            
            # Add location if it doesn't exist
            self.add_location(location)
            
            # Add edge
            self.add_relationship(character, location, "located_at")
    
    # ==================== QUERIES ====================
    
    def get_character(self, name: str) -> Optional[Dict[str, Any]]:
        """Get character data by name."""
        return self.entities["characters"].get(name)
    
    def get_character_trait(self, name: str, trait: str) -> Optional[Any]:
        """Get a specific trait for a character."""
        char = self.get_character(name)
        if char:
            return char.get("traits", {}).get(trait)
        return None
    
    def get_all_characters(self) -> List[Dict[str, Any]]:
        """Get all characters."""
        return list(self.entities["characters"].values())
    
    def get_location(self, name: str) -> Optional[Dict[str, Any]]:
        """Get location data by name."""
        return self.entities["locations"].get(name)
    
    def get_state(self) -> Dict[str, Any]:
        """Get full state (for continuity checking)."""
        return {
            "characters": list(self.entities["characters"].values()),
            "locations": list(self.entities["locations"].values()),
            "objects": list(self.entities["objects"].values()),
            "events": self.entities["events"],
            "timeline": self.timeline
        }
    
    # ==================== VISUALIZATION ====================
    
    def get_visualization_data(self) -> Dict[str, Any]:
        """
        Get graph data formatted for react-force-graph-3d.
        
        Returns:
            {"nodes": [...], "links": [...]}
        """
        nodes = []
        links = []
        
        # Convert nodes
        for node_id, data in self.graph.nodes(data=True):
            nodes.append({
                "id": node_id,
                "name": node_id,
                "type": data.get("type", "unknown"),
                "color": data.get("color", "#9E9E9E"),
                "size": data.get("size", 10),
                "data": data.get("data", {})
            })
        
        # Convert edges
        for source, target, data in self.graph.edges(data=True):
            links.append({
                "source": source,
                "target": target,
                "type": data.get("type", "related"),
                "label": data.get("label", ""),
                "color": data.get("color", "#9E9E9E")
            })
        
        return {"nodes": nodes, "links": links}
    
    # ==================== LOAD/SAVE ====================
    
    def load_state(self, state: Dict[str, Any]):
        """Load a pre-existing state (e.g., from demo_story.json)."""
        self.reset()
        
        # Load characters
        for char in state.get("characters", []):
            self.add_character(
                name=char.get("name", "Unknown"),
                traits=char.get("physical_traits", {}),
                status=char.get("status", "unknown"),
                first_appearance=char.get("first_appearance", "unknown")
            )
            
            # Load relationships
            for rel in char.get("relationships", []):
                # Delay relationship creation - target might not exist yet
                pass
        
        # Load locations
        for loc in state.get("locations", []):
            self.add_location(
                name=loc.get("name", "Unknown"),
                location_type=loc.get("type", "unknown"),
                description=loc.get("description", "")
            )
        
        # Load objects
        for obj in state.get("objects", []):
            self.add_object(
                name=obj.get("name", "Unknown"),
                owner=obj.get("owner"),
                location=obj.get("location"),
                significance=obj.get("significance", "")
            )
        
        # Now create relationships (all nodes exist)
        for char in state.get("characters", []):
            name = char.get("name")
            for rel in char.get("relationships", []):
                target = rel.get("target")
                rel_type = rel.get("type", "knows")
                if target:
                    self.add_relationship(name, target, rel_type)
        
        # Load events
        for event in state.get("events", []):
            self.add_event(
                description=event.get("description", ""),
                characters=event.get("characters_involved", []),
                location=event.get("location"),
                temporal_marker=event.get("temporal_marker", "unknown")
            )
        
        # Load timeline
        self.timeline = state.get("timeline", [])
    
    def to_json(self) -> str:
        """Export graph state as JSON."""
        return json.dumps(self.get_state(), indent=2)
    
    def get_stats(self) -> Dict[str, int]:
        """Get graph statistics."""
        return {
            "characters": len(self.entities["characters"]),
            "locations": len(self.entities["locations"]),
            "objects": len(self.entities["objects"]),
            "events": len(self.entities["events"]),
            "nodes": self.graph.number_of_nodes(),
            "edges": self.graph.number_of_edges()
        }


# Singleton instance
_graph_instance: Optional[KnowledgeGraph] = None

def get_graph() -> KnowledgeGraph:
    """Get or create the singleton KnowledgeGraph instance."""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = KnowledgeGraph()
    return _graph_instance


# Quick test
if __name__ == "__main__":
    graph = KnowledgeGraph()
    
    print("\n" + "="*50)
    print("ENGINE 3 TEST: The Detective (Graph)")
    print("="*50)
    
    # Add some entities
    graph.add_character("Elena Vasquez", {"eye_color": "green", "age": 42})
    graph.add_character("Marcus Chen", {"eye_color": "brown"})
    graph.add_location("Horizon", "starship", "The main starship")
    graph.add_relationship("Elena Vasquez", "Marcus Chen", "colleague")
    graph.add_relationship("Elena Vasquez", "Horizon", "commands")
    
    print(f"\nGraph stats: {graph.get_stats()}")
    
    vis_data = graph.get_visualization_data()
    print(f"\nNodes ({len(vis_data['nodes'])}):")
    for node in vis_data['nodes']:
        print(f"  - {node['name']} ({node['type']})")
    
    print(f"\nLinks ({len(vis_data['links'])}):")
    for link in vis_data['links']:
        print(f"  - {link['source']} --{link['label']}--> {link['target']}")
