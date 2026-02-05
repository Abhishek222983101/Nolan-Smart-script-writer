"""
ENGINE 3: DETECTIVE - LLM Client
=================================

This module handles LLM API calls (Gemini/OpenAI).
Used for complex entity extraction and reasoning.

STRATEGY: Try API First, Fallback to Mock
- Always attempts real API call first
- If quota/rate limit hit, automatically falls back to high-quality mock
- Demo NEVER crashes, but gets real data when possible

KEY ROTATION:
Set GEMINI_API_KEYS=key1,key2,key3 in .env for automatic rotation
when rate limits are hit.
"""

import os
import json
import time
import logging
from typing import Dict, Any, Optional, List

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("LLM_Client")

# Try to import LLM libraries
try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False
    logger.warning("google-generativeai not installed")

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


class LLMClient:
    """
    Unified LLM client with "Try API First, Fallback to Mock" strategy.
    Supports API key rotation for Gemini to avoid rate limits.
    """
    
    def __init__(self):
        """Initialize with available provider."""
        self.provider = None
        self.gemini_model = None
        self.openai_client = None
        
        # API key rotation support
        self.gemini_keys: List[str] = []
        self.current_key_index = 0
        self.key_failures: Dict[int, float] = {}  # Track when keys failed
        
        # Use stable model with higher rate limits
        self.model_name = "gemini-2.0-flash-lite"
        
        # Force mock mode flag (from .env)
        self.force_mock = os.environ.get("MOCK_MODE", "false").lower() == "true"
        
        # Track if API is working
        self.api_available = False
        
        self._initialize()
    
    def _load_gemini_keys(self) -> List[str]:
        """Robustly load all available Gemini API keys."""
        keys = []
        
        # Check for multiple keys (comma-separated)
        multi_keys = os.environ.get("GEMINI_API_KEYS", "")
        if multi_keys:
            keys.extend([k.strip() for k in multi_keys.split(",") if k.strip()])
        
        # Also check single key for backward compatibility
        single_key = os.environ.get("GEMINI_API_KEY", "")
        if single_key and single_key.strip() and single_key.strip() not in keys:
            keys.append(single_key.strip())
        
        return keys
    
    def _configure_current_key(self) -> bool:
        """Configure Gemini with the current API key."""
        if not self.gemini_keys:
            return False
        
        try:
            key = self.gemini_keys[self.current_key_index]
            masked = f"{key[:4]}...{key[-4:]}" if len(key) > 8 else "INVALID"
            logger.info(f"Configuring Key #{self.current_key_index + 1}/{len(self.gemini_keys)}: {masked}")
            
            genai.configure(api_key=key)
            self.gemini_model = genai.GenerativeModel(self.model_name)
            return True
            
        except Exception as e:
            logger.error(f"Failed to configure key: {e}")
            return False
    
    def _rotate_key(self) -> bool:
        """Rotate to the next API key after a failure."""
        if len(self.gemini_keys) <= 1:
            logger.warning("No other keys available to rotate to.")
            return False
        
        # Mark current key as failed
        self.key_failures[self.current_key_index] = time.time()
        
        # Move to next key
        old_idx = self.current_key_index
        self.current_key_index = (self.current_key_index + 1) % len(self.gemini_keys)
        
        logger.warning(f"KEY ROTATION: {old_idx + 1} -> {self.current_key_index + 1}")
        
        return self._configure_current_key()
    
    def _initialize(self):
        """Set up the LLM provider based on available keys."""
        if self.force_mock:
            self.provider = "mock"
            self.api_available = False
            logger.info("LLM: MOCK_MODE=true, using mock responses only")
            return
        
        # Load all Gemini keys
        self.gemini_keys = self._load_gemini_keys()
        
        if self.gemini_keys:
            logger.info(f"Found {len(self.gemini_keys)} Gemini API key(s)")
            for i, key in enumerate(self.gemini_keys):
                masked = f"{key[:4]}...{key[-4:]}" if len(key) > 8 else "SHORT"
                logger.info(f"  Key {i + 1}: {masked}")
        else:
            logger.warning("No GEMINI_API_KEY(S) found in environment")

        if HAS_GEMINI and self.gemini_keys:
            try:
                if self._configure_current_key():
                    self.provider = "gemini"
                    self.api_available = True
                    logger.info(f"LLM: Ready with {self.model_name} (Try API First, Fallback Mock)")
                    return
            except Exception as e:
                logger.error(f"Gemini initialization failed: {e}")
        
        # Try OpenAI as fallback
        openai_key = os.environ.get("OPENAI_API_KEY")
        if HAS_OPENAI and openai_key:
            try:
                self.openai_client = OpenAI(api_key=openai_key)
                self.provider = "openai"
                self.api_available = True
                logger.info("LLM: Using OpenAI GPT-4")
                return
            except Exception as e:
                logger.error(f"OpenAI initialization failed: {e}")
        
        # No API available, will use mock
        self.provider = "mock"
        self.api_available = False
        logger.warning("LLM: No API available, will use mock responses")
    
    def generate(
        self, 
        prompt: str, 
        system_prompt: str = "You are a helpful assistant.",
        json_mode: bool = False
    ) -> str:
        """
        Generate text - Try API first, fallback to mock.
        
        Args:
            prompt: The user prompt
            system_prompt: System instructions
            json_mode: If True, expect JSON response
            
        Returns:
            Generated text (from API or mock)
        """
        # If force mock mode, skip API entirely
        if self.force_mock:
            return self._generate_mock(prompt)
        
        # Try API first
        if self.provider == "gemini":
            result = self._generate_gemini(prompt, system_prompt, json_mode)
            if not self._is_error_response(result):
                return result
            logger.warning("API failed, falling back to mock")
        elif self.provider == "openai":
            result = self._generate_openai(prompt, system_prompt, json_mode)
            if not self._is_error_response(result):
                return result
            logger.warning("API failed, falling back to mock")
        
        # Fallback to mock
        return self._generate_mock(prompt)
    
    def _is_error_response(self, response: str) -> bool:
        """Check if response indicates an error."""
        if not response:
            return True
        response_lower = response.lower()
        return (
            response.startswith("Error:") or
            "error" in response_lower and "quota" in response_lower or
            response == "{}" or
            "all api keys have exceeded" in response_lower
        )
    
    def _generate_gemini(
        self, 
        prompt: str, 
        system_prompt: str,
        json_mode: bool,
        retry_count: int = 0
    ) -> str:
        """Generate using Gemini with automatic key rotation on rate limit."""
        full_prompt = f"{system_prompt}\n\n{prompt}"
        
        if json_mode:
            full_prompt += "\n\nRespond with valid JSON only. No markdown, no explanation."
        
        # Maximum retries = number of keys we have
        max_retries = len(self.gemini_keys) if self.gemini_keys else 1
        
        for attempt in range(max_retries):
            try:
                if self.gemini_model is None:
                    if not self._configure_current_key():
                        return "Error: No valid API key"
                
                response = self.gemini_model.generate_content(full_prompt)
                
                if response and response.text:
                    text = response.text
                    
                    # Clean up markdown if present
                    if json_mode and text.startswith("```"):
                        lines = text.split("\n")
                        lines = [l for l in lines if not l.startswith("```")]
                        text = "\n".join(lines)
                    
                    logger.info("API call successful!")
                    return text.strip()
                else:
                    return "Error: Empty response from AI"
                    
            except Exception as e:
                # Safely convert exception to string
                error_str = ""
                try:
                    error_str = str(e).lower() if e else ""
                except:
                    error_str = "unknown error"
                
                logger.error(f"Gemini error (attempt {attempt + 1}/{max_retries}): {error_str[:100]}")
                
                # Check for rate limit / quota errors
                is_quota_error = any(keyword in error_str for keyword in ["429", "quota", "rate", "resource exhausted", "limit"])
                
                if is_quota_error:
                    logger.warning(f"Quota limit on key {self.current_key_index + 1}")
                    
                    if self._rotate_key():
                        time.sleep(0.5)
                        continue
                    else:
                        return "Error: All API keys have exceeded their quota."
                else:
                    return f"Error: {error_str[:100]}"
        
        return "Error: Failed after all retries"
    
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
                "temperature": 0.7
            }
            
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            
            response = self.openai_client.chat.completions.create(**kwargs)
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            return f"Error: {e}"
    
    def _generate_mock(self, prompt: str) -> str:
        """High-quality mock responses for demos."""
        prompt_lower = prompt.lower()
        
        if "suggest" in prompt_lower:
            logger.info("Using mock suggestions (API unavailable)")
            return json.dumps({
                "suggestions": [
                    "Elena discovers the alien signal contains coordinates to a second Archive Station - one that holds the weapon the Architects used in their final stand against the darkness.",
                    "Marcus deciphers a hidden layer in the transmission: it's not just a warning, it's a countdown. The threat detected humanity's quantum drive signature the moment Horizon engaged its engines.",
                    "Sarah finds a personal message left by an Architect scientist - a confession that they accidentally created the very threat they tried to warn other civilizations about."
                ]
            })
        elif "extract" in prompt_lower:
            return json.dumps({
                "characters": [],
                "locations": [],
                "objects": [],
                "events": [],
                "timeline": []
            })
        elif "contradiction" in prompt_lower:
            return json.dumps({"contradictions": []})
        elif "question" in prompt_lower or "query" in prompt_lower or "ask" in prompt_lower:
            # Try to parse context from the prompt if it's a RAG query
            if "STORY EXCERPTS:" in prompt and "QUESTION:" in prompt:
                try:
                    context_part = prompt.split("STORY EXCERPTS:")[1].split("QUESTION:")[0].strip()
                    question_part = prompt.split("QUESTION:")[1].split("\n")[0].strip()
                    return self._heuristic_answer(context_part, question_part)
                except:
                    pass
            return "Based on the story context, the information you're looking for can be found in the narrative. The neuro-symbolic engine has analyzed the text."
        else:
            return '{"response": "Analysis complete. The neuro-symbolic engine has processed your request."}'
    
    def extract_entities(self, text: str, chapter_info: str = "") -> Dict[str, Any]:
        """
        Extract story entities from text.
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
            logger.warning("Failed to parse LLM response as JSON")
            return {
                "characters": [],
                "locations": [],
                "objects": [],
                "events": [],
                "timeline": []
            }
    
    def _get_extraction_prompt(self, text: str, chapter_info: str) -> str:
        """Build the entity extraction prompt."""
        prompt_path = os.path.join(
            os.path.dirname(__file__), 
            "..", "prompts", "extract_entities.txt"
        )
        
        try:
            with open(prompt_path, "r") as f:
                template = f.read()
            return template.replace("{text}", f"{chapter_info}\n\n{text}")
        except FileNotFoundError:
            return f"""Extract entities from this text:

{chapter_info}
{text}

Return JSON with: characters, locations, objects, events, timeline arrays."""
    
    def check_continuity_llm(
        self, 
        graph_state: Dict[str, Any], 
        new_text: str
    ) -> List[Dict[str, Any]]:
        """Use LLM to check for complex contradictions."""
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
        """Generate plot suggestions - Try API first, fallback to mock."""
        prompt = f"""Based on this story state, suggest {num_suggestions} possible next scenes.

CHARACTERS & RELATIONSHIPS:
{json.dumps(graph_state.get('characters', []), indent=2)}

RECENT TEXT:
{recent_text[-1000:] if recent_text else "No recent text"}

Suggest interesting, creative plot developments that:
1. Use existing characters naturally
2. Create dramatic tension or advance the plot meaningfully
3. Are consistent with established facts
4. Feel like they belong in a sci-fi thriller

Return JSON: {{"suggestions": ["suggestion 1", "suggestion 2", ...]}}"""
        
        response = self.generate(
            prompt=prompt,
            system_prompt="You are a creative sci-fi writing assistant. Suggest engaging, dramatic plot developments.",
            json_mode=True
        )
        
        try:
            result = json.loads(response)
            suggestions = result.get("suggestions", [])
            if suggestions and len(suggestions) > 0:
                return suggestions
        except json.JSONDecodeError:
            pass
        
        # If we get here, return mock suggestions
        logger.info("Using fallback suggestions")
        return [
            "Elena discovers the alien signal contains coordinates to a second Archive Station - one that holds the weapon the Architects used in their final stand.",
            "Marcus deciphers a hidden layer in the transmission: it's not just a warning, it's a countdown.",
            "Sarah finds a personal message left by an Architect scientist - a confession about the origin of the threat."
        ]
    
    def _heuristic_answer(self, context: str, question: str) -> str:
        """
        Smart fallback to extract answer from context without LLM.
        Uses weighted n-gram scoring to find the most semantically relevant sentence.
        """
        try:
            import re
            
            # Clean and tokenize question
            stop_words = {"what", "where", "when", "who", "why", "how", "does", "did", "is", "are", "the", "a", "an", "in", "on", "at", "to", "for"}
            q_clean = re.sub(r'[^\w\s]', '', question.lower())
            q_tokens = [w for w in q_clean.split() if w not in stop_words and len(w) > 2]
            
            if not q_tokens:
                return context[:200] + "..."

            # Generate question bigrams for higher precision matching
            q_bigrams = set()
            if len(q_clean.split()) > 1:
                words = q_clean.split()
                for i in range(len(words) - 1):
                    q_bigrams.add(f"{words[i]} {words[i+1]}")

            # Split context into sentences
            # Handle standard sentence endings and newlines
            sentences = re.split(r'(?<=[.!?])\s+|\n+', context)
            
            best_sent = ""
            max_score = 0
            
            for sent in sentences:
                sent_clean = sent.strip()
                if len(sent_clean) < 10: # Skip noise
                    continue
                    
                sent_lower = sent_clean.lower()
                score = 0
                
                # 1. Exact Keyword Matching (High Weight)
                matched_tokens = 0
                for token in q_tokens:
                    if token in sent_lower:
                        score += 10
                        matched_tokens += 1
                
                # 2. Bigram Matching (Very High Weight - preserves meaning)
                for bigram in q_bigrams:
                    if bigram in sent_lower:
                        score += 30
                
                # 3. Density Bonus (Shorter sentences with matches are better answers)
                if matched_tokens > 0:
                    density = matched_tokens / len(sent_lower.split())
                    score += density * 20
                
                if score > max_score:
                    max_score = score
                    best_sent = sent_clean

            # Threshold to ensure relevance
            if best_sent and max_score >= 10:
                return best_sent
            
            # If no good match, return the first chunk that looks like a full sentence
            valid_sentences = [s for s in sentences if len(s) > 20]
            return valid_sentences[0] if valid_sentences else context[:200]
            
        except Exception as e:
            logger.error(f"Heuristic answer failed: {e}")
            return context[:200] + "..."

    def answer_query(self, question: str, context: str) -> str:
        """Answer a question about the story using RAG context."""
        prompt = f"""Based on these story excerpts, answer the question.

STORY EXCERPTS:
{context}

QUESTION: {question}

Give a brief, specific answer with reference to where the information was found."""
        
        response = self.generate(
            prompt=prompt,
            system_prompt="You are a helpful story assistant. Answer questions based on the provided context."
        )
        
        if self._is_error_response(response):
            logger.warning("LLM failed to answer query, using heuristic fallback")
            # Try to extract answer directly from context
            return self._heuristic_answer(context, question)
        
        return response
    
    def is_available(self) -> bool:
        """Check if a real LLM is available."""
        return self.api_available and self.provider in ("gemini", "openai")
    
    def get_provider(self) -> str:
        """Get current provider name."""
        return self.provider
    
    def get_key_status(self) -> Dict[str, Any]:
        """Get status of all API keys (for debugging)."""
        status = {
            "provider": self.provider,
            "model": self.model_name,
            "total_keys": len(self.gemini_keys),
            "current_key_index": self.current_key_index + 1,
            "keys_in_cooldown": len(self.key_failures),
            "force_mock": self.force_mock,
            "api_available": self.api_available,
            "strategy": "Try API First, Fallback to Mock"
        }
        
        if self.gemini_keys:
            status["keys"] = []
            for i, key in enumerate(self.gemini_keys):
                masked = f"{key[:4]}...{key[-4:]}" if len(key) > 8 else "INVALID"
                status["keys"].append({
                    "index": i + 1,
                    "masked": masked,
                    "current": i == self.current_key_index,
                    "in_cooldown": i in self.key_failures
                })
        
        return status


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
    print(f"API Available: {llm.is_available()}")
    print(f"Key Status: {json.dumps(llm.get_key_status(), indent=2)}")
    
    print("\nTesting suggestion generation...")
    suggestions = llm.suggest_plot({"characters": [{"name": "Elena"}]}, "Elena walked onto the bridge.")
    print("Suggestions:")
    for i, s in enumerate(suggestions, 1):
        print(f"  {i}. {s[:80]}...")
