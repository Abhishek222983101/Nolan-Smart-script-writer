"""
NOLAN Configuration
===================

Environment detection and configuration.
Set these in your .env file or environment.
"""

import os
from typing import Optional

# Load .env file if present
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


class Config:
    """Application configuration."""
    
    # API Keys
    GEMINI_API_KEY: Optional[str] = os.environ.get("GEMINI_API_KEY")
    OPENAI_API_KEY: Optional[str] = os.environ.get("OPENAI_API_KEY")
    
    # Mode detection
    MOCK_MODE: bool = os.environ.get("MOCK_MODE", "false").lower() == "true"
    DEBUG: bool = os.environ.get("DEBUG", "false").lower() == "true"
    
    # GPU detection (for teammate's machine)
    HAS_GPU: bool = False
    try:
        import torch
        HAS_GPU = torch.cuda.is_available()
    except ImportError:
        pass
    
    # Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    PROMPTS_DIR = os.path.join(BASE_DIR, "prompts")
    DEMO_STORY_PATH = os.path.join(DATA_DIR, "demo_story.json")
    
    # API settings
    API_HOST: str = os.environ.get("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.environ.get("API_PORT", "8000"))
    CORS_ORIGINS: list = ["*"]  # Restrict in production
    
    # Feature flags
    ENABLE_SPACY: bool = os.environ.get("ENABLE_SPACY", "true").lower() == "true"
    ENABLE_MEMORY: bool = os.environ.get("ENABLE_MEMORY", "true").lower() == "true"
    ENABLE_TENSION: bool = os.environ.get("ENABLE_TENSION", "true").lower() == "true"
    
    @classmethod
    def get_llm_provider(cls) -> str:
        """Determine which LLM provider to use."""
        if cls.MOCK_MODE:
            return "mock"
        if cls.GEMINI_API_KEY:
            return "gemini"
        if cls.OPENAI_API_KEY:
            return "openai"
        return "mock"
    
    @classmethod
    def print_status(cls):
        """Print configuration status."""
        print("\n" + "="*50)
        print("NOLAN Configuration")
        print("="*50)
        print(f"Mode: {'MOCK' if cls.MOCK_MODE else 'PRODUCTION'}")
        print(f"LLM Provider: {cls.get_llm_provider()}")
        print(f"GPU Available: {cls.HAS_GPU}")
        print(f"Spacy Enabled: {cls.ENABLE_SPACY}")
        print(f"Memory Enabled: {cls.ENABLE_MEMORY}")
        print(f"Tension Model: {cls.ENABLE_TENSION}")
        print(f"Debug: {cls.DEBUG}")
        print("="*50 + "\n")


# Print on import if debug
if Config.DEBUG:
    Config.print_status()
