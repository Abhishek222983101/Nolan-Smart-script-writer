# Entity Extraction Module
# Uses LLM (OpenAI/Gemini) to extract story entities

import json
import os
from typing import Optional, Dict, Any

# Try OpenAI first, fall back to mock for testing
try:
    from openai import AsyncOpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import google.generativeai as genai
    HAS_GEMINI = True
except ImportError:
    HAS_GEMINI = False


def load_prompt(prompt_name: str) -> str:
    """Load a prompt template from the prompts directory."""
    prompt_path = os.path.join(os.path.dirname(__file__), "..", "prompts", f"{prompt_name}.txt")
    with open(prompt_path, "r") as f:
        return f.read()


async def extract_with_openai(text: str, prompt_template: str) -> Dict[str, Any]:
    """Extract entities using OpenAI API."""
    client = AsyncOpenAI()
    
    prompt = prompt_template.replace("{text}", text)
    
    response = await client.chat.completions.create(
        model="gpt-4o",  # or gpt-4o-mini for faster/cheaper
        messages=[
            {"role": "system", "content": "You are a precise story analysis engine. Always respond with valid JSON only."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.1  # Low temperature for consistency
    )
    
    return json.loads(response.choices[0].message.content)


async def extract_with_gemini(text: str, prompt_template: str) -> Dict[str, Any]:
    """Extract entities using Gemini API."""
    # Configure with API key from environment
    genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
    
    model = genai.GenerativeModel("gemini-1.5-flash")
    
    prompt = prompt_template.replace("{text}", text)
    full_prompt = f"""You are a precise story analysis engine. 
Analyze the following and respond with ONLY valid JSON, no markdown, no explanation.

{prompt}"""
    
    response = await model.generate_content_async(full_prompt)
    
    # Clean up response (remove markdown code blocks if present)
    content = response.text
    if content.startswith("```"):
        content = content.split("```")[1]
        if content.startswith("json"):
            content = content[4:]
    content = content.strip()
    
    return json.loads(content)


def mock_extraction(text: str) -> Dict[str, Any]:
    """
    Mock extraction for testing without API keys.
    Returns a basic structure.
    """
    # Simple heuristic extraction
    characters = []
    
    # Look for common character introduction patterns
    import re
    
    # Pattern: "Name, a/an/the [description]"
    name_patterns = [
        r"([A-Z][a-z]+ [A-Z][a-z]+)",  # Full names
        r"(?:Captain|Dr\.|Doctor|Mr\.|Mrs\.|Ms\.) ([A-Z][a-z]+)",  # Titles
    ]
    
    found_names = set()
    for pattern in name_patterns:
        matches = re.findall(pattern, text)
        found_names.update(matches)
    
    for name in found_names:
        characters.append({
            "name": name,
            "aliases": [],
            "physical_traits": {},
            "status": "alive",
            "occupation": "unknown",
            "relationships": [],
            "first_appearance": "current_text",
            "last_seen_location": "unknown"
        })
    
    return {
        "characters": characters,
        "locations": [],
        "objects": [],
        "events": [],
        "timeline": []
    }


async def extract_entities_from_text(
    text: str,
    chapter_number: Optional[int] = None,
    chapter_title: Optional[str] = None
) -> Dict[str, Any]:
    """
    Main extraction function. Tries available LLM providers in order.
    """
    # Load the extraction prompt template
    try:
        prompt_template = load_prompt("extract_entities")
    except FileNotFoundError:
        # Fallback prompt
        prompt_template = """Extract all characters, locations, objects, and events from this text.
Return as JSON with keys: characters, locations, objects, events, timeline.

TEXT:
{text}"""
    
    # Add chapter context if provided
    if chapter_number or chapter_title:
        context = f"\n\nContext: "
        if chapter_number:
            context += f"Chapter {chapter_number}"
        if chapter_title:
            context += f" - {chapter_title}"
        text = context + "\n\n" + text
    
    # Try extraction methods in order
    try:
        if HAS_OPENAI and os.environ.get("OPENAI_API_KEY"):
            return await extract_with_openai(text, prompt_template)
    except Exception as e:
        print(f"OpenAI extraction failed: {e}")
    
    try:
        if HAS_GEMINI and os.environ.get("GEMINI_API_KEY"):
            return await extract_with_gemini(text, prompt_template)
    except Exception as e:
        print(f"Gemini extraction failed: {e}")
    
    # Fallback to mock extraction
    print("Using mock extraction (no API keys available)")
    return mock_extraction(text)


# Quick test
if __name__ == "__main__":
    import asyncio
    
    test_text = """
    Captain Elena Vasquez stood on the bridge, her green eyes fixed on the viewport.
    Dr. Marcus Chen, the young physicist, adjusted his glasses nervously.
    "The signal is artificial," Marcus said. "Coming from Kepler-442b."
    """
    
    result = asyncio.run(extract_entities_from_text(test_text, chapter_number=1))
    print(json.dumps(result, indent=2))
