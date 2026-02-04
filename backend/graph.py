# Knowledge Graph Module
# Manages story entities and relationships using NetworkX

import networkx as nx
from typing import Dict, Any, List, Optional
import json


class KnowledgeGraph:
    """
    Knowledge graph for story entities.
    Uses NetworkX for graph operations and provides data for react-force-graph visualization.
    """
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self.entities = {
            "characters": {},
            "locations": {},
            "objects": {},
            "events": []
        }
        self.timeline = []
    
    def reset(self):
        """Reset the graph to empty state."""
        self.graph = nx.DiGraph()
        self.entities = {
            "characters": {},
            "locations": {},
            "objects": {},
            "events": []
        }
        self.timeline = []
    
    def load_state(self, state: Dict[str, Any]):
        """Load a pre-existing state (for demo loading)."""
        self.reset()
        
        # Load characters
        for char in state.get("characters", []):
            name = char.get("name", "Unknown")
            self.entities["characters"][name] = char
            self._add_character_node(char)
        
        # Load locations
        for loc in state.get("locations", []):
            name = loc.get("name", "Unknown")
            self.entities["locations"][name] = loc
            self._add_location_node(loc)
        
        # Load objects
        for obj in state.get("objects", []):
            name = obj.get("name", "Unknown")
            self.entities["objects"][name] = obj
            self._add_object_node(obj)
        
        # Load events
        self.entities["events"] = state.get("events", [])
        for event in self.entities["events"]:
            self._add_event_edges(event)
        
        # Load timeline
        self.timeline = state.get("timeline", [])
        
        # Create relationship edges
        self._build_relationship_edges()
    
    def _add_character_node(self, char: Dict[str, Any]):
        """Add a character node to the graph."""
        name = char.get("name", "Unknown")
        self.graph.add_node(
            name,
            type="character",
            label=name,
            color="#4CAF50",  # Green for characters
            size=15,
            data=char
        )
    
    def _add_location_node(self, loc: Dict[str, Any]):
        """Add a location node to the graph."""
        name = loc.get("name", "Unknown")
        self.graph.add_node(
            name,
            type="location",
            label=name,
            color="#2196F3",  # Blue for locations
            size=12,
            data=loc
        )
    
    def _add_object_node(self, obj: Dict[str, Any]):
        """Add an object node to the graph."""
        name = obj.get("name", "Unknown")
        self.graph.add_node(
            name,
            type="object",
            label=name,
            color="#FF9800",  # Orange for objects
            size=8,
            data=obj
        )
    
    def _add_event_edges(self, event: Dict[str, Any]):
        """Add edges for an event connecting characters and locations."""
        location = event.get("location")
        characters = event.get("characters_involved", [])
        
        for char in characters:
            if location and self.graph.has_node(char) and self.graph.has_node(location):
                self.graph.add_edge(
                    char, location,
                    type="was_at",
                    label="was at",
                    color="#9E9E9E"
                )
    
    def _build_relationship_edges(self):
        """Build edges from character relationships."""
        for name, char in self.entities["characters"].items():
            relationships = char.get("relationships", [])
            for rel in relationships:
                target = rel.get("target")
                rel_type = rel.get("type", "knows")
                
                if target and self.graph.has_node(target):
                    self.graph.add_edge(
                        name, target,
                        type=rel_type,
                        label=rel_type,
                        color=self._get_relationship_color(rel_type)
                    )
    
    def _get_relationship_color(self, rel_type: str) -> str:
        """Get color for different relationship types."""
        colors = {
            "father": "#E91E63",
            "mother": "#E91E63",
            "child": "#E91E63",
            "daughter": "#E91E63",
            "son": "#E91E63",
            "sibling": "#E91E63",
            "friend": "#4CAF50",
            "enemy": "#F44336",
            "lover": "#E91E63",
            "colleague": "#9C27B0",
            "knows": "#9E9E9E"
        }
        return colors.get(rel_type, "#9E9E9E")
    
    def update(self, new_entities: Dict[str, Any]):
        """Update the graph with newly extracted entities."""
        # Update characters
        for char in new_entities.get("characters", []):
            name = char.get("name", "Unknown")
            if name in self.entities["characters"]:
                # Merge with existing
                existing = self.entities["characters"][name]
                self._merge_character(existing, char)
            else:
                # Add new
                self.entities["characters"][name] = char
                self._add_character_node(char)
        
        # Update locations
        for loc in new_entities.get("locations", []):
            name = loc.get("name", "Unknown")
            if name not in self.entities["locations"]:
                self.entities["locations"][name] = loc
                self._add_location_node(loc)
        
        # Update objects
        for obj in new_entities.get("objects", []):
            name = obj.get("name", "Unknown")
            if name not in self.entities["objects"]:
                self.entities["objects"][name] = obj
                self._add_object_node(obj)
        
        # Add events
        for event in new_entities.get("events", []):
            self.entities["events"].append(event)
            self._add_event_edges(event)
        
        # Update timeline
        new_timeline = new_entities.get("timeline", [])
        self.timeline.extend(new_timeline)
        
        # Rebuild relationship edges
        self._build_relationship_edges()
    
    def _merge_character(self, existing: Dict, new: Dict):
        """Merge new character data with existing."""
        # Update physical traits (keep existing if new is empty)
        existing_traits = existing.get("physical_traits", {})
        new_traits = new.get("physical_traits", {})
        for key, value in new_traits.items():
            if value:  # Only update if new value is not empty
                existing_traits[key] = value
        existing["physical_traits"] = existing_traits
        
        # Update status if changed
        if new.get("status"):
            existing["status"] = new["status"]
        
        # Update last seen location
        if new.get("last_seen_location"):
            existing["last_seen_location"] = new["last_seen_location"]
        
        # Add new relationships
        existing_rels = existing.get("relationships", [])
        new_rels = new.get("relationships", [])
        existing_targets = {r["target"] for r in existing_rels}
        for rel in new_rels:
            if rel.get("target") not in existing_targets:
                existing_rels.append(rel)
        existing["relationships"] = existing_rels
    
    def get_state(self) -> Dict[str, Any]:
        """Get the current state of all entities."""
        return {
            "characters": list(self.entities["characters"].values()),
            "locations": list(self.entities["locations"].values()),
            "objects": list(self.entities["objects"].values()),
            "events": self.entities["events"],
            "timeline": self.timeline
        }
    
    def get_entity(self, entity_type: str, name: str) -> Optional[Dict[str, Any]]:
        """Get a specific entity by type and name."""
        if entity_type == "events":
            return None  # Events don't have names
        return self.entities.get(entity_type, {}).get(name)
    
    def get_graph_data(self) -> Dict[str, Any]:
        """
        Get graph data in format compatible with react-force-graph.
        Returns nodes and links arrays.
        """
        nodes = []
        links = []
        
        # Convert nodes
        for node_id, data in self.graph.nodes(data=True):
            nodes.append({
                "id": node_id,
                "name": data.get("label", node_id),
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
        
        return {
            "nodes": nodes,
            "links": links
        }
    
    def get_character_traits(self, name: str) -> Dict[str, Any]:
        """Get physical traits for a character (for continuity checking)."""
        char = self.entities["characters"].get(name, {})
        return char.get("physical_traits", {})
    
    def get_character_status(self, name: str) -> str:
        """Get status (alive/dead) for a character."""
        char = self.entities["characters"].get(name, {})
        return char.get("status", "unknown")


# Quick test
if __name__ == "__main__":
    kg = KnowledgeGraph()
    
    # Test data
    test_entities = {
        "characters": [
            {
                "name": "Elena Vasquez",
                "physical_traits": {"eye_color": "green", "age": 42},
                "status": "alive",
                "relationships": [{"target": "Marcus Chen", "type": "colleague"}]
            },
            {
                "name": "Marcus Chen",
                "physical_traits": {"eye_color": "brown"},
                "status": "alive",
                "relationships": []
            }
        ],
        "locations": [
            {"name": "Horizon", "type": "starship"}
        ]
    }
    
    kg.update(test_entities)
    graph_data = kg.get_graph_data()
    print(json.dumps(graph_data, indent=2))
