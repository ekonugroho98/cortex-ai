"""
Pydantic models for Elasticsearch API
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List


class SearchRequest(BaseModel):
    """Request model for Elasticsearch search"""
    index: str = Field(..., description="Index name or pattern (e.g., logs-*, my-index)")
    query: Optional[Dict[str, Any]] = Field(None, description="Elasticsearch query DSL")
    size: int = Field(10, ge=1, le=10000, description="Number of results to return")
    from_: int = Field(0, ge=0, description="Starting offset", alias="from")
    sort: Optional[List[str]] = Field(None, description="Sort fields (e.g., ['@timestamp:desc'])")
    source_fields: Optional[List[str]] = Field(None, description="Fields to return", alias="_source")

    class Config:
        populate_by_name = True


class CountRequest(BaseModel):
    """Request model for counting documents"""
    index: str = Field(..., description="Index name or pattern")
    query: Optional[Dict[str, Any]] = Field(None, description="Filter query DSL")


class AggregateRequest(BaseModel):
    """Request model for aggregation queries"""
    index: str = Field(..., description="Index name or pattern")
    aggregations: Dict[str, Any] = Field(..., description="Aggregation DSL")
    query: Optional[Dict[str, Any]] = Field(None, description="Filter query (optional)")
    size: int = Field(0, ge=0, le=100, description="Documents to return (0 for aggs only)")


class SearchResponse(BaseModel):
    """Response model for search results"""
    status: str
    index: str
    took: int
    timed_out: bool
    total_hits: int
    max_score: Optional[float]
    hits: List[Dict[str, Any]]
    aggregations: Optional[Dict[str, Any]] = None
    query: Optional[Dict[str, Any]] = None


class CountResponse(BaseModel):
    """Response model for count results"""
    status: str
    index: str
    count: int
    query: Optional[Dict[str, Any]] = None


class IndexInfo(BaseModel):
    """Index information model"""
    index: str
    health: str
    status: str
    docs_count: int
    store_size: str
    pri_store_size: str


class IndicesListResponse(BaseModel):
    """Response model for indices list"""
    status: str
    count: int
    indices: List[IndexInfo]


class ClusterInfoResponse(BaseModel):
    """Response model for cluster info"""
    status: str
    name: str
    cluster_name: str
    version: Dict[str, Any]
    tagline: str


class ClusterHealthResponse(BaseModel):
    """Response model for cluster health"""
    status: str
    cluster_name: str
    status_code: str  # green, yellow, red
    number_of_nodes: int
    active_shards: int
    relocating_shards: int
    initializing_shards: int
    unassigned_shards: int


class ErrorResponse(BaseModel):
    """Error response model"""
    status: str
    error_code: str
    message: str
    details: Optional[Dict[str, Any]] = None
