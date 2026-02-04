# Nolan Script Writer - Backend
# FastAPI server for story analysis and knowledge graph management

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import json
import os

from extraction import extract_entities_from_text
from graph import KnowledgeGraph
from continuity import check_continuity

app = FastAPI(title="Nolan Script Writer API", version="1.0.0")

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, restrict this
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory knowledge graph (for hackathon; use DB in production)
knowledge_graph = KnowledgeGraph()

# Request/Response Models
class AnalyzeTextRequest(BaseModel):
    text: str
    chapter_number: Optional[int] = None
    chapter_title: Optional[str] = None

class QueryRequest(BaseModel):
    question: str

class ContinuityAlert(BaseModel):
    type: str
    severity: str
    entity: str
    attribute: str
    original_value: str
    new_value: str
    original_location: str
    new_location: str
    message: str
    suggestion: str

class AnalyzeResponse(BaseModel):
    entities: Dict[str, Any]
    contradictions: List[Dict[str, Any]]
    graph_data: Dict[str, Any]

# API Routes

@app.get("/")
async def root():
    return {"message": "Nolan Script Writer API", "status": "running"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/analyze", response_model=AnalyzeResponse)
async def analyze_text(request: AnalyzeTextRequest):
    """
    Analyze new text, extract entities, check for continuity errors,
    and update the knowledge graph.
    """
    try:
        # Step 1: Extract entities from new text
        new_entities = await extract_entities_from_text(
            request.text,
            chapter_number=request.chapter_number,
            chapter_title=request.chapter_title
        )
        
        # Step 2: Check for contradictions against existing graph
        contradictions = await check_continuity(
            existing_graph=knowledge_graph.get_state(),
            new_entities=new_entities,
            new_text=request.text
        )
        
        # Step 3: Update knowledge graph (even if contradictions exist)
        knowledge_graph.update(new_entities)
        
        # Step 4: Return results
        return AnalyzeResponse(
            entities=new_entities,
            contradictions=contradictions,
            graph_data=knowledge_graph.get_graph_data()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph")
async def get_graph():
    """
    Get the current knowledge graph data for visualization.
    Returns nodes and links in a format compatible with react-force-graph.
    """
    return knowledge_graph.get_graph_data()


@app.get("/entities")
async def get_entities():
    """
    Get all extracted entities organized by type.
    """
    return knowledge_graph.get_state()


@app.get("/entity/{entity_type}/{entity_name}")
async def get_entity(entity_type: str, entity_name: str):
    """
    Get details about a specific entity.
    """
    entity = knowledge_graph.get_entity(entity_type, entity_name)
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return entity


@app.post("/query")
async def query_story(request: QueryRequest):
    """
    Ask a question about the story using RAG.
    """
    # TODO: Implement RAG query
    # For now, return a placeholder
    return {
        "question": request.question,
        "answer": "RAG query not yet implemented. Coming soon!",
        "sources": []
    }


@app.post("/reset")
async def reset_graph():
    """
    Reset the knowledge graph to empty state.
    """
    knowledge_graph.reset()
    return {"message": "Knowledge graph reset successfully"}


@app.post("/load-demo")
async def load_demo():
    """
    Load the pre-seeded demo story for guaranteed demo success.
    """
    try:
        demo_path = os.path.join(os.path.dirname(__file__), "..", "data", "demo_story.json")
        with open(demo_path, "r") as f:
            demo_data = json.load(f)
        
        # Load pre-extracted entities
        knowledge_graph.load_state(demo_data["extracted_entities"])
        
        return {
            "message": "Demo story loaded successfully",
            "title": demo_data["title"],
            "chapters": len(demo_data["chapters"]),
            "graph_data": knowledge_graph.get_graph_data()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/demo-chapters")
async def get_demo_chapters():
    """
    Get demo story chapters for the editor.
    """
    try:
        demo_path = os.path.join(os.path.dirname(__file__), "..", "data", "demo_story.json")
        with open(demo_path, "r") as f:
            demo_data = json.load(f)
        
        return {
            "title": demo_data["title"],
            "chapters": demo_data["chapters"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Finternet Integration (P2 - if time permits)
class LockFundsRequest(BaseModel):
    user_id: str
    amount: float

class UsePremiumFeatureRequest(BaseModel):
    user_id: str
    feature: str  # "deep_scan", "ai_suggestions", "export"

@app.post("/finternet/lock")
async def lock_funds(request: LockFundsRequest):
    """
    Lock funds for premium AI features using Finternet.
    """
    # TODO: Implement Finternet integration
    return {
        "message": "Finternet integration placeholder",
        "user_id": request.user_id,
        "amount_locked": request.amount,
        "intent_id": "demo_intent_123"
    }


@app.post("/finternet/use-feature")
async def use_premium_feature(request: UsePremiumFeatureRequest):
    """
    Use a premium feature (completes a milestone).
    """
    feature_costs = {
        "deep_scan": 10.0,
        "ai_suggestions": 5.0,
        "export": 15.0
    }
    
    return {
        "message": f"Used {request.feature}",
        "cost": feature_costs.get(request.feature, 0),
        "milestone_completed": True
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
