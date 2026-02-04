"""
NOLAN API Server
=================

FastAPI server exposing all NOLAN functionality.

ENDPOINTS:
  GET  /           - Health check
  GET  /status     - Detailed status
  POST /analyze    - Analyze text, update graph, check continuity
  GET  /graph      - Get current graph for visualization
  POST /query      - RAG query ("When did Sarah appear?")
  POST /suggest    - Get AI plot suggestions
  POST /load-demo  - Load demo story
  GET  /chapters   - Get demo chapters
  POST /reset      - Reset everything

RUN:
  cd ~/nolan-scriptwriter
  uvicorn API.main:app --reload --host 0.0.0.0 --port 8000
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from API.config import Config
from API.models import (
    AnalyzeTextRequest, AnalyzeResponse,
    QueryRequest, QueryResponse,
    SuggestRequest, SuggestResponse,
    StatusResponse, DemoLoadResponse, ChaptersResponse
)
from PIPELINE.orchestrator import NolanPipeline, get_pipeline


# ==================== APP SETUP ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    Config.print_status()
    print("NOLAN API Starting...")
    
    # Initialize pipeline
    pipeline = get_pipeline()
    print(f"Pipeline ready: {pipeline.get_status()['engines']}")
    
    yield
    
    # Shutdown
    print("NOLAN API Shutting down...")


app = FastAPI(
    title="NOLAN - Smart Script Writer",
    description="AI-powered script editor with knowledge graph and continuity checking",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== HEALTH ENDPOINTS ====================

@app.get("/")
async def root():
    """Health check."""
    return {
        "name": "NOLAN API",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health")
async def health():
    """Simple health check."""
    return {"status": "healthy"}


@app.get("/status", response_model=StatusResponse)
async def status():
    """Detailed status of all engines."""
    pipeline = get_pipeline()
    status = pipeline.get_status()
    
    return StatusResponse(
        status="running",
        engines=status["engines"],
        graph_stats=status["graph"]
    )


# ==================== CORE ENDPOINTS ====================

@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeTextRequest):
    """
    Analyze text: extract entities, update graph, check continuity.
    
    This is the main endpoint for processing new text.
    """
    try:
        pipeline = get_pipeline()
        
        result = pipeline.process_text(
            text=request.text,
            chapter_number=request.chapter_number,
            chapter_title=request.chapter_title,
            store_in_memory=request.store_in_memory
        )
        
        return AnalyzeResponse(
            entities=result["entities"],
            graph_data=result["graph_data"],
            contradictions=result["contradictions"],
            tension_score=result.get("tension_score"),
            stats=result["stats"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph")
async def get_graph():
    """
    Get current knowledge graph for visualization.
    
    Returns format compatible with react-force-graph-3d.
    """
    pipeline = get_pipeline()
    return pipeline.graph.get_visualization_data()


@app.get("/entities")
async def get_entities():
    """Get all entities organized by type."""
    pipeline = get_pipeline()
    return pipeline.graph.get_state()


@app.get("/entity/{entity_type}/{entity_name}")
async def get_entity(entity_type: str, entity_name: str):
    """Get details about a specific entity."""
    pipeline = get_pipeline()
    
    if entity_type == "characters":
        entity = pipeline.graph.get_character(entity_name)
    elif entity_type == "locations":
        entity = pipeline.graph.get_location(entity_name)
    else:
        entity = None
    
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    return entity


# ==================== RAG QUERY ENDPOINT ====================

@app.post("/query", response_model=QueryResponse)
async def query_story(request: QueryRequest):
    """
    Ask a question about the story using RAG.
    
    Examples:
    - "When did Sarah first appear?"
    - "What color are Elena's eyes?"
    - "What happened in Chapter 3?"
    """
    try:
        pipeline = get_pipeline()
        result = pipeline.query_memory(request.question)
        
        return QueryResponse(
            question=request.question,
            answer=result["answer"],
            sources=result["sources"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== AI ASSISTANT ENDPOINT ====================

@app.post("/suggest", response_model=SuggestResponse)
async def suggest_plot(request: SuggestRequest):
    """
    Get AI plot suggestions based on current story state.
    """
    try:
        pipeline = get_pipeline()
        suggestions = pipeline.suggest_plot(request.recent_text)
        
        return SuggestResponse(suggestions=suggestions)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== DEMO ENDPOINTS ====================

@app.post("/load-demo", response_model=DemoLoadResponse)
async def load_demo():
    """
    Load the pre-seeded demo story.
    
    This is the safety net for the demo - guaranteed to work.
    """
    try:
        pipeline = get_pipeline()
        
        if not os.path.exists(Config.DEMO_STORY_PATH):
            raise HTTPException(
                status_code=404, 
                detail=f"Demo story not found at {Config.DEMO_STORY_PATH}"
            )
        
        result = pipeline.load_demo_story(Config.DEMO_STORY_PATH)
        
        return DemoLoadResponse(
            message="Demo story loaded successfully",
            title=result["title"],
            chapter_count=len(result["chapters"]),
            graph_data=result["graph_data"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/chapters", response_model=ChaptersResponse)
async def get_chapters():
    """Get demo story chapters for the editor."""
    try:
        import json
        
        if not os.path.exists(Config.DEMO_STORY_PATH):
            raise HTTPException(status_code=404, detail="Demo story not found")
        
        with open(Config.DEMO_STORY_PATH, "r") as f:
            demo_data = json.load(f)
        
        return ChaptersResponse(
            title=demo_data["title"],
            chapters=demo_data["chapters"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==================== UTILITY ENDPOINTS ====================

@app.post("/reset")
async def reset_pipeline():
    """Reset the pipeline (clear graph and memory)."""
    pipeline = get_pipeline()
    pipeline.reset()
    return {"message": "Pipeline reset successfully"}


# ==================== MAIN ====================

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=Config.API_HOST,
        port=Config.API_PORT,
        reload=True
    )
