"""
API Models - Pydantic Schemas
==============================
Request/Response models for the API.
"""

from pydantic import BaseModel
from typing import Optional, List, Dict, Any


# ==================== REQUESTS ====================

class AnalyzeTextRequest(BaseModel):
    """Request to analyze new text."""
    text: str
    chapter_number: Optional[int] = None
    chapter_title: Optional[str] = None
    store_in_memory: bool = True


class QueryRequest(BaseModel):
    """Request to query story memory."""
    question: str


class SuggestRequest(BaseModel):
    """Request for plot suggestions."""
    recent_text: str = ""
    num_suggestions: int = 3


# ==================== RESPONSES ====================

class Entity(BaseModel):
    """A story entity."""
    name: str
    type: str
    data: Dict[str, Any] = {}


class Contradiction(BaseModel):
    """A continuity error."""
    type: str
    severity: str
    entity: str
    attribute: str
    original_value: str
    new_value: str
    message: str
    suggestion: str


class GraphNode(BaseModel):
    """A node in the knowledge graph."""
    id: str
    name: str
    type: str
    color: str
    size: int
    data: Dict[str, Any] = {}


class GraphLink(BaseModel):
    """An edge in the knowledge graph."""
    source: str
    target: str
    type: str
    label: str
    color: str


class GraphData(BaseModel):
    """Knowledge graph data for visualization."""
    nodes: List[GraphNode]
    links: List[GraphLink]


class AnalyzeResponse(BaseModel):
    """Response from text analysis."""
    entities: Dict[str, Any]
    graph_data: Dict[str, Any]
    contradictions: List[Dict[str, Any]]
    tension_score: Optional[float] = None
    stats: Dict[str, Any] = {}


class QueryResponse(BaseModel):
    """Response from story query."""
    question: str
    answer: str
    sources: List[Dict[str, Any]]


class SuggestResponse(BaseModel):
    """Response with plot suggestions."""
    suggestions: List[str]


class StatusResponse(BaseModel):
    """API status response."""
    status: str
    engines: Dict[str, bool]
    graph_stats: Dict[str, int]


class DemoLoadResponse(BaseModel):
    """Response from loading demo story."""
    message: str
    title: str
    chapter_count: int
    graph_data: Dict[str, Any]


class ChaptersResponse(BaseModel):
    """Response with demo chapters."""
    title: str
    chapters: List[Dict[str, Any]]
