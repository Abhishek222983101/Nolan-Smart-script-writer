"""
ENGINE 3: DETECTIVE - LLM Client
=================================

This module handles LLM API calls (Gemini/OpenAI).
Used for complex entity extraction and reasoning.

SUPPORTED PROVIDERS:
- Gemini (preferred, cheaper)
- OpenAI (fallback)
- Mock (for development without API keys)
"""

import os
import json
from typing import Dict, Any, Optional, List

# Try to import LLM libraries
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


class LLMClient:
    """
    Unified LLM client supporting multiple providers.
    """
    
    def __init__(self):
        """Initialize with available provider."""
        self.provider = None
        self.gemini_model = None
        self.openai_client = None
        
        self._initialize()
    
    def _initialize(self):
        """Set up the LLM provider based on available keys."""
        # Try Gemini first (cheaper, faster)
        gemini_key = os.environ.get("GEMINI_API_KEY")
        if HAS_GEMINI and gemini_key:
            try:
                genai.configure(api_key=gemini_key)
                self.gemini_model = genai.GenerativeModel("gemini-1.5-flash")
                self.provider = "gemini"
                print("LLM: Using Gemini 1.5 Flash")
                return
            except Exception as e:
                print(f"Gemini initialization failed: {e}")
        
        # Try OpenAI
        openai_key = os.environ.get("OPENAI_API_KEY")
        if HAS_OPENAI and openai_key:
            try:
                self.openai_client = OpenAI(api_key=openai_key)
                self.provider = "openai"
                print("LLM: Using OpenAI GPT-4")
                return
            except Exception as e:
                print(f"OpenAI initialization failed: {e}")
        
        # Fall back to mock
        self.provider = "mock"
        print("LLM: Using mock mode (no API keys)")
    
    def generate(
        self, 
        prompt: str, 
        system_prompt: str = "You are a helpful assistant.",
        json_mode: bool = False
    ) -> str:
        """
        Generate text from LLM.
        
        Args:
            prompt: The user prompt
            system_prompt: System instructions
            json_mode: If True, expect JSON response
            
        Returns:
            Generated text
        """
        if self.provider == "gemini":
            return self._generate_gemini(prompt, system_prompt, json_mode)
        elif self.provider == "openai":
            return self._generate_openai(prompt, system_prompt, json_mode)
        else:
            return self._generate_mock(prompt)
    
    def _generate_gemini(
        self, 
        prompt: str, 
        system_prompt: str,
        json_mode: bool
    ) -> str:
        """Generate using Gemini."""
        full_prompt = f"{system_prompt}\n\n{prompt}"
        
        if json_mode:
            full_prompt += "\n\nRespond with valid JSON only. No markdown, no explanation."
        
        try:
            response = self.gemini_model.generate_content(full_prompt)
            text = response.text
            
            # Clean up markdown if present
            if json_mode and text.startswith("```"):
                lines = text.split("\n")
                # Remove first and last lines (```json and ```)
                lines = [l for l in lines if not l.startswith("```")]
                text = "\n".join(lines)
            
            return text.strip()
        except Exception as e:
            print(f"Gemini generation error: {e}")
            return "{}" if json_mode else f"Error: {e}"
    
    def _generate_openai(
        self, 
        prompt: str, 
        system_prompt: str,
        json_mode: bool
    ) -> str:
        """Generate using OpenAI."""
        try:
            kwargs = {
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1
            }
            
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            
            response = self.openai_client.chat.completions.create(**kwargs)
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"OpenAI generation error: {e}")
            return "{}" if json_mode else f"Error: {e}"
    
    def _generate_mock(self, prompt: str) -> str:
        """Mock generation for testing."""
        # Return minimal valid response
        if "extract" in prompt.lower():
            return json.dumps({
                "characters": [],
                "locations": [],
                "objects": [],
                "events": [],
                "timeline": []
            })
        elif "contradiction" in prompt.lower():
            return json.dumps({"contradictions": []})
        else:
            return '{"response": "Mock response - no LLM configured"}'
    
    def extract_entities(self, text: str, chapter_info: str = "") -> Dict[str, Any]:
        """
        Extract story entities from text.
        
        Args:
            text: Story text to analyze
            chapter_info: Optional chapter context
            
        Returns:
            Extracted entities dictionary
        """
        prompt = self._get_extraction_prompt(text, chapter_info)
        
        response = self.generate(
            prompt=prompt,
            system_prompt="You are a precise story analysis engine. Extract entities accurately.",
            json_mode=True
        )
        
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            print(f"Failed to parse LLM response as JSON")
            return {
                "characters": [],
                "locations": [],
                "objects": [],
                "events": [],
                "timeline": []
            }
    
    def _get_extraction_prompt(self, text: str, chapter_info: str) -> str:
        """Build the entity extraction prompt."""
        # Try to load from prompts file
        prompt_path = os.path.join(
            os.path.dirname(__file__), 
            "..", "prompts", "extract_entities.txt"
        )
        
        try:
            with open(prompt_path, "r") as f:
                template = f.read()
            return template.replace("{text}", f"{chapter_info}\n\n{text}")
        except FileNotFoundError:
            # Fallback minimal prompt
            return f"""Extract entities from this text:

{chapter_info}
{text}

Return JSON with: characters, locations, objects, events, timeline arrays."""
    
    def check_continuity_llm(
        self, 
        graph_state: Dict[str, Any], 
        new_text: str
    ) -> List[Dict[str, Any]]:
        """
        Use LLM to check for complex contradictions.
        
        Args:
            graph_state: Current knowledge graph state
            new_text: New text being added
            
        Returns:
            List of contradictions found
        """
        prompt = f"""Check for contradictions between existing story data and new text.

EXISTING DATA:
{json.dumps(graph_state, indent=2)}

NEW TEXT:
{new_text}

Find any contradictions like:
- Physical trait changes
- Dead characters appearing alive
- Timeline impossibilities
- Location conflicts

Return JSON: {{"contradictions": [...]}}
Each contradiction should have: type, severity, entity, message, suggestion"""
        
        response = self.generate(
            prompt=prompt,
            system_prompt="You are a continuity checker. Find story contradictions.",
            json_mode=True
        )
        
        try:
            result = json.loads(response)
            return result.get("contradictions", [])
        except json.JSONDecodeError:
            return []
    
    def suggest_plot(
        self, 
        graph_state: Dict[str, Any], 
        recent_text: str,
        num_suggestions: int = 3
    ) -> List[str]:
        """
        Generate plot suggestions based on current story state.
        
        Args:
            graph_state: Current knowledge graph
            recent_text: Recent story text
            num_suggestions: Number of suggestions to generate
            
        Returns:
            List of plot suggestions
        """
        prompt = f"""Based on this story state, suggest {num_suggestions} possible next scenes.

CHARACTERS & RELATIONSHIPS:
{json.dumps(graph_state.get('characters', []), indent=2)}

RECENT TEXT:
{recent_text[-1000:]}

Suggest interesting plot developments that:
1. Use existing characters
2. Create tension or advance the plot
3. Are consistent with established facts

Return JSON: {{"suggestions": ["suggestion 1", "suggestion 2", ...]}}"""
        
        response = self.generate(
            prompt=prompt,
            system_prompt="You are a creative writing assistant. Suggest engaging plot developments.",
            json_mode=True
        )
        
        try:
            result = json.loads(response)
            return result.get("suggestions", [])
        except json.JSONDecodeError:
            return ["Continue with character development", "Add a plot twist", "Introduce conflict"]
    
    def is_available(self) -> bool:
        """Check if a real LLM is available."""
        return self.provider in ("gemini", "openai")
    
    def get_provider(self) -> str:
        """Get current provider name."""
        return self.provider


# Singleton instance
_llm_instance: Optional[LLMClient] = None

def get_llm() -> LLMClient:
    """Get or create singleton LLMClient."""
    global _llm_instance
    if _llm_instance is None:
        _llm_instance = LLMClient()
    return _llm_instance


# Quick test
if __name__ == "__main__":
    print("\n" + "="*50)
    print("ENGINE 3 TEST: The Detective (LLM)")
    print("="*50)
    
    llm = LLMClient()
    print(f"\nProvider: {llm.get_provider()}")
    print(f"Available: {llm.is_available()}")
    
    if llm.is_available():
        test_text = "Captain Elena walked onto the bridge, her green eyes scanning for threats."
        print(f"\nTest extraction...")
        result = llm.extract_entities(test_text)
        print(f"Characters found: {[c.get('name') for c in result.get('characters', [])]}")
    else:
        print("\nNo API key configured. Set GEMINI_API_KEY or OPENAI_API_KEY")
