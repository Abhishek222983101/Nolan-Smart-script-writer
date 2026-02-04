# Continuity Checking Module
# Detects contradictions between existing story state and new text

import json
import os
from typing import Dict, Any, List, Optional

# Try LLM providers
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


def rule_based_continuity_check(
    existing_graph: Dict[str, Any],
    new_entities: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Rule-based continuity checking (faster, more reliable than pure LLM).
    Checks for common contradiction types.
    """
    contradictions = []
    
    existing_characters = {c["name"]: c for c in existing_graph.get("characters", [])}
    
    for new_char in new_entities.get("characters", []):
        name = new_char.get("name", "")
        
        if name in existing_characters:
            existing = existing_characters[name]
            
            # Check physical traits
            existing_traits = existing.get("physical_traits", {})
            new_traits = new_char.get("physical_traits", {})
            
            for trait, new_value in new_traits.items():
                if not new_value:
                    continue
                    
                old_value = existing_traits.get(trait)
                if old_value and old_value != new_value:
                    contradictions.append({
                        "type": "PHYSICAL_CHANGE",
                        "severity": "critical",
                        "entity": name,
                        "attribute": trait,
                        "original_value": old_value,
                        "new_value": new_value,
                        "original_location": existing.get("first_appearance", "earlier"),
                        "new_location": "current text",
                        "message": f"{name}'s {trait} changed from '{old_value}' to '{new_value}'",
                        "suggestion": f"Consider using '{old_value}' instead, or update the earlier reference"
                    })
            
            # Check resurrection
            existing_status = existing.get("status", "unknown")
            new_status = new_char.get("status", "unknown")
            
            if existing_status == "dead" and new_status == "alive":
                contradictions.append({
                    "type": "RESURRECTION",
                    "severity": "critical",
                    "entity": name,
                    "attribute": "status",
                    "original_value": "dead",
                    "new_value": "alive",
                    "original_location": existing.get("first_appearance", "earlier"),
                    "new_location": "current text",
                    "message": f"{name} was previously marked as dead but appears alive",
                    "suggestion": "Is this a flashback? If not, revise the death scene or current appearance"
                })
    
    return contradictions


async def llm_continuity_check(
    existing_graph: Dict[str, Any],
    new_text: str
) -> List[Dict[str, Any]]:
    """
    LLM-based continuity checking for complex contradictions.
    """
    try:
        prompt_template = load_prompt("check_continuity")
    except FileNotFoundError:
        prompt_template = """Check for contradictions between existing story data and new text.
        
EXISTING DATA:
{existing_graph}

NEW TEXT:
{new_text}

Return JSON with "contradictions" array."""
    
    prompt = prompt_template.replace(
        "{existing_graph}", 
        json.dumps(existing_graph, indent=2)
    ).replace(
        "{new_text}",
        new_text
    )
    
    try:
        if HAS_OPENAI and os.environ.get("OPENAI_API_KEY"):
            client = AsyncOpenAI()
            response = await client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a continuity checker. Find contradictions. Respond with JSON only."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.1
            )
            result = json.loads(response.choices[0].message.content)
            return result.get("contradictions", [])
    except Exception as e:
        print(f"LLM continuity check failed: {e}")
    
    try:
        if HAS_GEMINI and os.environ.get("GEMINI_API_KEY"):
            genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
            model = genai.GenerativeModel("gemini-1.5-flash")
            
            response = await model.generate_content_async(
                f"Respond with JSON only.\n\n{prompt}"
            )
            
            content = response.text
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            result = json.loads(content.strip())
            return result.get("contradictions", [])
    except Exception as e:
        print(f"Gemini continuity check failed: {e}")
    
    return []


async def check_continuity(
    existing_graph: Dict[str, Any],
    new_entities: Dict[str, Any],
    new_text: str
) -> List[Dict[str, Any]]:
    """
    Main continuity checking function.
    Combines rule-based checks (fast, reliable) with LLM checks (complex cases).
    """
    all_contradictions = []
    
    # Step 1: Rule-based checks (always run, fast)
    rule_contradictions = rule_based_continuity_check(existing_graph, new_entities)
    all_contradictions.extend(rule_contradictions)
    
    # Step 2: LLM-based checks (if API available and graph isn't empty)
    if existing_graph.get("characters") or existing_graph.get("locations"):
        try:
            llm_contradictions = await llm_continuity_check(existing_graph, new_text)
            
            # Deduplicate (avoid reporting same issue twice)
            existing_messages = {c["message"] for c in all_contradictions}
            for cont in llm_contradictions:
                if cont.get("message") not in existing_messages:
                    all_contradictions.append(cont)
        except Exception as e:
            print(f"LLM check failed, using rule-based only: {e}")
    
    return all_contradictions


def check_specific_contradiction(
    entity_name: str,
    attribute: str,
    old_value: Any,
    new_value: Any
) -> Optional[Dict[str, Any]]:
    """
    Check a specific potential contradiction.
    Useful for real-time checking as user types.
    """
    if old_value and new_value and old_value != new_value:
        # Determine severity
        critical_attrs = ["eye_color", "hair_color", "status", "age"]
        severity = "critical" if attribute in critical_attrs else "warning"
        
        return {
            "type": "ATTRIBUTE_CHANGE",
            "severity": severity,
            "entity": entity_name,
            "attribute": attribute,
            "original_value": old_value,
            "new_value": new_value,
            "message": f"{entity_name}'s {attribute} changed from '{old_value}' to '{new_value}'"
        }
    
    return None


# Quick test
if __name__ == "__main__":
    import asyncio
    
    existing = {
        "characters": [
            {
                "name": "Elena Vasquez",
                "physical_traits": {"eye_color": "green"},
                "status": "alive",
                "first_appearance": "Chapter 1"
            }
        ]
    }
    
    new = {
        "characters": [
            {
                "name": "Elena Vasquez",
                "physical_traits": {"eye_color": "blue"},
                "status": "alive"
            }
        ]
    }
    
    contradictions = rule_based_continuity_check(existing, new)
    print(json.dumps(contradictions, indent=2))
