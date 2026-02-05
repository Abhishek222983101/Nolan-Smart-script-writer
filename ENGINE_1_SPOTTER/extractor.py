"""
ENGINE 1: SPOTTER - Named Entity Recognition
=============================================

This module extracts named entities from text using Spacy.
It's fast, deterministic, and runs locally on CPU.

ENTITIES DETECTED:
- PERSON: Character names
- GPE/LOC: Locations (cities, countries, places)
- ORG: Organizations
- DATE/TIME: Temporal markers
- PRODUCT: Named objects

USAGE:
    from ENGINE_1_SPOTTER.extractor import SpotterEngine
    
    spotter = SpotterEngine()
    result = spotter.extract("Elena walked into the command deck.")
    # Returns: {"entities": [{"text": "Elena", "label": "PERSON", ...}], ...}
"""

import os
import sys
import re
from typing import Dict, List, Any, Optional

# Try to load Spacy, fall back gracefully if not installed
try:
    import spacy
    from spacy.tokens import Doc
    HAS_SPACY = True
except ImportError:
    HAS_SPACY = False
    print("WARNING: Spacy not installed. Using mock extraction.")


class SpotterEngine:
    """
    Named Entity Recognition engine using Spacy.
    Falls back to regex-based extraction if Spacy is not available.
    """
    
    def __init__(self, model_name: str = "en_core_web_sm"):
        """
        Initialize the Spotter engine.
        
        Args:
            model_name: Spacy model to use. Default is small English model.
        """
        self.model_name = model_name
        self.nlp = None
        self._load_model()
    
    def _load_model(self):
        """Load the Spacy model."""
        if not HAS_SPACY:
            print("Spacy not available, using mock mode")
            return
        
        try:
            self.nlp = spacy.load(self.model_name)
            print(f"Loaded Spacy model: {self.model_name}")
        except OSError:
            print(f"Model '{self.model_name}' not found. Attempting download...")
            try:
                os.system(f"python -m spacy download {self.model_name}")
                self.nlp = spacy.load(self.model_name)
                print(f"Downloaded and loaded: {self.model_name}")
            except Exception as e:
                print(f"Could not download model: {e}")
                print("Falling back to mock extraction")
    
    def extract(self, text: str) -> Dict[str, Any]:
        """
        Extract named entities from text.
        
        Args:
            text: The input text to analyze
            
        Returns:
            Dictionary containing:
            - entities: List of extracted entities with metadata
            - characters: List of PERSON entities (convenience)
            - locations: List of GPE/LOC entities (convenience)
            - raw_text: Original input text
        """
        if self.nlp is None:
            return self._mock_extract(text)
        
        # Process text with Spacy
        doc = self.nlp(text)
        
        entities = []
        characters = []
        locations = []
        organizations = []
        
        for ent in doc.ents:
            entity_data = {
                "text": ent.text,
                "label": ent.label_,
                "start": ent.start_char,
                "end": ent.end_char,
                "description": spacy.explain(ent.label_) or ent.label_
            }
            entities.append(entity_data)
            
            # Categorize by type
            if ent.label_ == "PERSON":
                characters.append(ent.text)
            elif ent.label_ in ("GPE", "LOC", "FAC"):
                locations.append(ent.text)
            elif ent.label_ == "ORG":
                # Check if this ORG might actually be a person name
                # (Spacy sometimes misclassifies uncommon names)
                if len(ent.text.split()) <= 2 and ent.text[0].isupper():
                    # If it's followed by age or trait patterns, likely a person
                    context = text[max(0, ent.start_char-10):min(len(text), ent.end_char+50)]
                    if re.search(r'(eyes|hair|years?\s*old|walked|said|stood)', context, re.IGNORECASE):
                        characters.append(ent.text)
                    else:
                        organizations.append(ent.text)
                else:
                    organizations.append(ent.text)
        
        # Extract additional context using dependency parsing
        character_actions = self._extract_actions(doc, characters)
        
        # FALLBACK: Also find title-based names that Spacy might miss
        # E.g., "Commander Shepard", "Captain Elena"
        title_pattern = r'\b(Captain|Commander|Doctor|Dr\.|Admiral|Lieutenant|Detective|Agent|Professor|Lord|Lady|King|Queen|Prince|Princess|General|Sergeant|Officer|Mr\.|Mrs\.|Ms\.)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b'
        title_matches = re.findall(title_pattern, text)
        for title, name in title_matches:
            full_name = f"{title} {name}".replace("Dr.", "Doctor")
            # Add if not already found by Spacy
            if name not in characters and full_name not in characters:
                characters.append(name)  # Add just the name for consistency
                entities.append({
                    "text": f"{title} {name}",
                    "label": "PERSON",
                    "start": text.find(f"{title} {name}"),
                    "end": text.find(f"{title} {name}") + len(f"{title} {name}"),
                    "description": "Person (title-based detection)"
                })
        
        return {
            "entities": entities,
            "characters": list(set(characters)),  # Dedupe
            "locations": list(set(locations)),
            "organizations": list(set(organizations)),
            "character_actions": character_actions,
            "sentence_count": len(list(doc.sents)),
            "raw_text": text
        }
    
    def _extract_actions(self, doc: 'Doc', characters: List[str]) -> Dict[str, List[str]]:
        """
        Extract what actions characters are performing.
        Uses dependency parsing to find verb associations.
        """
        if not HAS_SPACY or self.nlp is None:
            return {}
        
        actions = {}
        
        for token in doc:
            # Find verbs
            if token.pos_ == "VERB":
                # Find the subject of this verb
                for child in token.children:
                    if child.dep_ in ("nsubj", "nsubjpass"):
                        char_name = child.text
                        # Check if it's one of our characters
                        for known_char in characters:
                            if char_name.lower() in known_char.lower() or known_char.lower() in char_name.lower():
                                if known_char not in actions:
                                    actions[known_char] = []
                                actions[known_char].append(token.lemma_)  # Use lemma for consistency
        
        return actions
    
    def extract_traits_from_text(self, text: str, character_name: str) -> Dict[str, Any]:
        """
        Extract physical traits for a character from surrounding text.
        Uses regex patterns to find common trait descriptions.
        
        Args:
            text: The full text to search
            character_name: The character name to find traits for
            
        Returns:
            Dictionary of traits like {"eye_color": "green", "age": 42}
        """
        traits = {}
        
        # Get the character's first name for flexible matching
        first_name = character_name.split()[0] if character_name else ""
        
        # Build pattern to find sentences about this character
        # Matches: "Elena has green eyes" or "her green eyes" near character mention
        name_pattern = rf"(?:{re.escape(character_name)}|{re.escape(first_name)}|[Ss]he|[Hh]er|[Hh]is|[Hh]e)"
        
        # ===== EYE COLOR =====
        eye_patterns = [
            rf"{name_pattern}(?:'s|s)?\s+(?:\w+\s+){{0,3}}(blue|green|brown|hazel|grey|gray|black|amber|violet)\s+eyes",
            rf"(blue|green|brown|hazel|grey|gray|black|amber|violet)\s+eyes\s+(?:\w+\s+){{0,3}}(?:of\s+)?{name_pattern}",
            rf"{name_pattern}\s+(?:had|has|with)\s+(?:\w+\s+){{0,2}}(blue|green|brown|hazel|grey|gray|black|amber|violet)\s+eyes",
            rf"eyes\s+(?:were|are)\s+(blue|green|brown|hazel|grey|gray|black|amber|violet)",
            # General pattern: "with [color] eyes" anywhere in same sentence as character
            rf"with\s+(blue|green|brown|hazel|grey|gray|black|amber|violet)\s+eyes",
            # Pattern: "[color] eyes" near the character name
            rf"(blue|green|brown|hazel|grey|gray|black|amber|violet)\s+eyes",
        ]
        
        for pattern in eye_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                traits["eye_color"] = match.group(1).lower()
                break
        
        # ===== HAIR COLOR =====
        hair_patterns = [
            rf"{name_pattern}(?:'s|s)?\s+(?:\w+\s+){{0,3}}(blonde|blond|black|brown|red|auburn|silver|grey|gray|white|dark|golden)\s+hair",
            rf"(blonde|blond|black|brown|red|auburn|silver|grey|gray|white|dark|golden)\s+hair(?:ed)?\s+(?:\w+\s+){{0,3}}{name_pattern}",
            rf"{name_pattern}\s+(?:had|has|with)\s+(?:\w+\s+){{0,2}}(blonde|blond|black|brown|red|auburn|silver|grey|gray|white|dark|golden)\s+hair",
        ]
        
        for pattern in hair_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                traits["hair_color"] = match.group(1).lower()
                break
        
        # ===== AGE =====
        age_patterns = [
            rf"{name_pattern}[,\s]+(?:who\s+(?:was|is)\s+)?(?:aged?\s+)?(\d{{1,3}})\s*(?:years?\s*old|years?\s*of\s*age)?",
            rf"{name_pattern}[,\s]+(?:a\s+)?(\d{{1,3}})-year-old",
            rf"[Aa]t\s+(\d{{1,3}})[,\s]+{name_pattern}",
            rf"{name_pattern}[,\s]+(?:now\s+)?(\d{{1,3}})[,\s]",
        ]
        
        for pattern in age_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                age = int(match.group(1))
                if 1 <= age <= 150:  # Sanity check
                    traits["age"] = age
                    break
        
        # ===== HEIGHT =====
        height_patterns = [
            rf"{name_pattern}[,\s]+(?:a\s+)?(tall|short|towering|petite|average[- ]height)",
            rf"(tall|short|towering|petite)\s+(?:\w+\s+){{0,2}}{name_pattern}",
        ]
        
        for pattern in height_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                traits["height"] = match.group(1).lower()
                break
        
        # ===== BUILD/PHYSIQUE =====
        build_patterns = [
            rf"{name_pattern}[,\s]+(?:a\s+)?(muscular|slim|slender|stocky|athletic|thin|broad)",
            rf"(muscular|slim|slender|stocky|athletic|thin|broad)\s+(?:\w+\s+){{0,2}}{name_pattern}",
        ]
        
        for pattern in build_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                traits["build"] = match.group(1).lower()
                break
        
        # ===== DISTINGUISHING FEATURES =====
        feature_patterns = [
            rf"{name_pattern}(?:'s)?\s+(?:\w+\s+){{0,2}}(glasses|spectacles|beard|mustache|scar|tattoo|piercing)",
            rf"(glasses|spectacles|beard|mustache|scar|tattoo|piercing)\s+(?:\w+\s+){{0,3}}{name_pattern}",
            rf"{name_pattern}\s+(?:wore|had|with)\s+(?:\w+\s+){{0,2}}(glasses|spectacles|a beard|a mustache|a scar)",
        ]
        
        features = []
        for pattern in feature_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                feature = match.lower().replace("a ", "")
                if feature not in features:
                    features.append(feature)
        
        if features:
            traits["features"] = features
        
        # ===== OCCUPATION/TITLE =====
        title_patterns = [
            rf"(Captain|Commander|Doctor|Dr\.|Professor|Admiral|Lieutenant|Sergeant|Detective|Agent)\s+{re.escape(first_name)}",
            rf"{name_pattern}[,\s]+(?:the|a)\s+(captain|commander|doctor|scientist|pilot|engineer|linguist|soldier)",
        ]
        
        for pattern in title_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                title = match.group(1).replace("Dr.", "Doctor").title()
                traits["occupation"] = title
                break
        
        return traits
    
    def extract_with_traits(self, text: str) -> Dict[str, Any]:
        """
        Extract entities AND their physical traits from text.
        This is the enhanced version that makes the graph truly dynamic.
        
        Args:
            text: The input text to analyze
            
        Returns:
            Dictionary with entities and their traits populated
        """
        # First, get basic entity extraction
        result = self.extract(text)
        
        # Now enhance each character with trait extraction
        enhanced_characters = []
        for char_name in result.get("characters", []):
            traits = self.extract_traits_from_text(text, char_name)
            enhanced_characters.append({
                "name": char_name,
                "physical_traits": traits,
                "status": "alive"
            })
        
        result["characters_with_traits"] = enhanced_characters
        
        return result
    
    def _mock_extract(self, text: str) -> Dict[str, Any]:
        """
        Fallback extraction using simple regex patterns.
        Used when Spacy is not available.
        """
        import re
        
        entities = []
        characters = []
        locations = []
        
        # Simple pattern: Capitalized words that look like names
        # Pattern: "FirstName LastName" or "Title Name"
        name_patterns = [
            r"\b(Captain|Dr\.|Doctor|Mr\.|Mrs\.|Ms\.|Commander|Admiral|Professor)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b",  # Two capitalized words
        ]
        
        found_names = set()
        for pattern in name_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    name = " ".join(match).strip()
                else:
                    name = match
                # Filter out common false positives
                if name not in ("The End", "Chapter One", "Part Two"):
                    found_names.add(name)
        
        for name in found_names:
            entities.append({
                "text": name,
                "label": "PERSON",
                "start": text.find(name),
                "end": text.find(name) + len(name),
                "description": "Person (mock extraction)"
            })
            characters.append(name)
        
        # Simple location detection (common sci-fi locations)
        location_keywords = [
            "bridge", "deck", "station", "planet", "ship", "room",
            "quarters", "bay", "corridor", "Earth", "Mars"
        ]
        
        for keyword in location_keywords:
            # Look for "the [keyword]" or "[Name] [keyword]"
            pattern = rf"\b(?:the\s+)?(\w+\s+)?{keyword}\b"
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                loc_name = f"{match}{keyword}".strip() if match else keyword
                if loc_name and loc_name not in locations:
                    locations.append(loc_name)
                    entities.append({
                        "text": loc_name,
                        "label": "LOC",
                        "start": text.lower().find(loc_name.lower()),
                        "end": text.lower().find(loc_name.lower()) + len(loc_name),
                        "description": "Location (mock extraction)"
                    })
        
        return {
            "entities": entities,
            "characters": list(set(characters)),
            "locations": list(set(locations)),
            "organizations": [],
            "character_actions": {},
            "sentence_count": text.count('.') + text.count('!') + text.count('?'),
            "raw_text": text,
            "_mock": True  # Flag indicating mock extraction was used
        }
    
    def is_available(self) -> bool:
        """Check if the Spacy model is loaded and ready."""
        return self.nlp is not None


# Singleton instance for easy import
_spotter_instance: Optional[SpotterEngine] = None

def get_spotter() -> SpotterEngine:
    """Get or create the singleton SpotterEngine instance."""
    global _spotter_instance
    if _spotter_instance is None:
        _spotter_instance = SpotterEngine()
    return _spotter_instance


# Quick test
if __name__ == "__main__":
    spotter = SpotterEngine()
    
    test_text = """
    Captain Elena Vasquez stood on the bridge of the starship Horizon, 
    her piercing green eyes fixed on the viewport. Dr. Marcus Chen, 
    the young physicist, adjusted his glasses nervously.
    "The signal is definitely artificial," Marcus said.
    """
    
    result = spotter.extract(test_text)
    
    print("\n" + "="*50)
    print("ENGINE 1 TEST: The Spotter")
    print("="*50)
    print(f"\nCharacters found: {result['characters']}")
    print(f"Locations found: {result['locations']}")
    print(f"\nAll entities:")
    for ent in result['entities']:
        print(f"  - {ent['text']} ({ent['label']})")
    
    if result.get('_mock'):
        print("\n[Using mock extraction - install Spacy for full features]")
