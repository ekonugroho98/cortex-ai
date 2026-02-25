"""
Elasticsearch API Endpoints
"""
from fastapi import APIRouter, HTTPException, status
from loguru import logger
from typing import Dict, Any, List

from app.models.elasticsearch import (
    SearchRequest,
    SearchResponse,
    CountRequest,
    CountResponse,
    AggregateRequest,
    IndexInfo,
    IndicesListResponse,
    ClusterInfoResponse,
    ClusterHealthResponse
)
from app.services.elasticsearch_service import elasticsearch_service

router = APIRouter(tags=["Elasticsearch"])


@router.get("/", response_model=Dict[str, Any])
async def root():
    """Elasticsearch module info"""
    return {
        "service": "Elasticsearch Connector",
        "version": "1.0.0",
        "enabled": elasticsearch_service.enabled,
        "endpoint": elasticsearch_service.base_url if elasticsearch_service.enabled else None,
        "docs": "/docs"
    }


@router.get("/health", response_model=Dict[str, Any])
async def health_check():
    """
    Check Elasticsearch connection health

    Returns cluster status and connection info
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": "ELASTICSEARCH_DISABLED",
                "message": "Elasticsearch integration is disabled in configuration"
            }
        )

    try:
        is_connected = await elasticsearch_service.test_connection()

        if not is_connected:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "error_code": "ELASTICSEARCH_CONNECTION_FAILED",
                    "message": "Failed to connect to Elasticsearch"
                }
            )

        # Get cluster health
        cluster_health = await elasticsearch_service.get_cluster_health()

        return {
            "status": "healthy",
            "elasticsearch_connected": True,
            "cluster_name": cluster_health.get("cluster_name", "unknown"),
            "cluster_status": cluster_health.get("status", "unknown"),
            "number_of_nodes": cluster_health.get("number_of_nodes", 0),
            "active_shards": cluster_health.get("active_shards", 0),
            "endpoint": elasticsearch_service.base_url
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Elasticsearch health check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": "HEALTH_CHECK_FAILED",
                "message": f"Health check failed: {str(e)}"
            }
        )


@router.get("/cluster/info", response_model=ClusterInfoResponse)
async def get_cluster_info():
    """
    Get Elasticsearch cluster information

    Returns cluster name, version, and metadata
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        info = await elasticsearch_service.get_cluster_info()

        return ClusterInfoResponse(
            status="success",
            name=info.get("name", ""),
            cluster_name=info.get("cluster_name", ""),
            version=info.get("version", {}),
            tagline=info.get("tagline", "")
        )

    except Exception as e:
        logger.error(f"Failed to get cluster info: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "CLUSTER_INFO_FAILED", "message": str(e)}
        )


@router.get("/cluster/health", response_model=ClusterHealthResponse)
async def get_cluster_health():
    """
    Get Elasticsearch cluster health

    Returns detailed health status including shards
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        health = await elasticsearch_service.get_cluster_health()

        return ClusterHealthResponse(
            status="success",
            cluster_name=health.get("cluster_name", ""),
            status_code=health.get("status", "unknown"),
            number_of_nodes=health.get("number_of_nodes", 0),
            active_shards=health.get("active_shards", 0),
            relocating_shards=health.get("relocating_shards", 0),
            initializing_shards=health.get("initializing_shards", 0),
            unassigned_shards=health.get("unassigned_shards", 0)
        )

    except Exception as e:
        logger.error(f"Failed to get cluster health: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "CLUSTER_HEALTH_FAILED", "message": str(e)}
        )


@router.get("/indices", response_model=IndicesListResponse)
async def list_indices():
    """
    List all Elasticsearch indices

    Returns index names, health, document counts, and sizes
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        indices = await elasticsearch_service.list_indices()

        # Transform to IndexInfo models
        index_infos = []
        for idx in indices:
            index_infos.append(
                IndexInfo(
                    index=idx.get("index", ""),
                    health=idx.get("health", "unknown"),
                    status=idx.get("status", "unknown"),
                    docs_count=idx.get("docs.count", 0),
                    store_size=idx.get("store.size", "0b"),
                    pri_store_size=idx.get("pri.store.size", "0b")
                )
            )

        return IndicesListResponse(
            status="success",
            count=len(index_infos),
            indices=index_infos
        )

    except Exception as e:
        logger.error(f"Failed to list indices: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "INDICES_LIST_FAILED", "message": str(e)}
        )


@router.get("/indices/{index_name}", response_model=Dict[str, Any])
async def get_index_details(index_name: str):
    """
    Get detailed information about a specific index

    Includes mapping, settings, and statistics
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        info = await elasticsearch_service.get_index_info(index_name)
        mapping = await elasticsearch_service.get_mapping(index_name)

        return {
            "status": "success",
            "index": index_name,
            "info": info,
            "mapping": mapping
        }

    except Exception as e:
        logger.error(f"Failed to get index details for {index_name}: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error_code": "INDEX_NOT_FOUND", "message": f"Index {index_name} not found or error: {str(e)}"}
        )


@router.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    Execute search query on Elasticsearch

    Supports full Elasticsearch Query DSL
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        logger.info(f"Searching index: {request.index}, query: {request.query}")

        result = await elasticsearch_service.search(
            index=request.index,
            query=request.query,
            size=request.size,
            from_=request.from_,
            sort=request.sort,
            _source=request.source_fields
        )

        hits = []
        for hit in result.get("hits", {}).get("hits", []):
            hits.append({
                "_id": hit.get("_id"),
                "_score": hit.get("_score"),
                "_source": hit.get("_source", {}),
                "_index": hit.get("_index")
            })

        return SearchResponse(
            status="success",
            index=request.index,
            took=result.get("took", 0),
            timed_out=result.get("timed_out", False),
            total_hits=result.get("hits", {}).get("total", {}).get("value", 0),
            max_score=result.get("hits", {}).get("max_score"),
            hits=hits,
            aggregations=result.get("aggregations"),
            query=request.query
        )

    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "SEARCH_FAILED", "message": str(e)}
        )


@router.post("/count", response_model=CountResponse)
async def count_documents(request: CountRequest):
    """
    Count documents matching query

    Returns count of documents
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        result = await elasticsearch_service.count(
            index=request.index,
            query=request.query
        )

        count = result.get("count", 0)

        return CountResponse(
            status="success",
            index=request.index,
            count=count,
            query=request.query
        )

    except Exception as e:
        logger.error(f"Count failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "COUNT_FAILED", "message": str(e)}
        )


@router.post("/aggregate")
async def aggregate(request: AggregateRequest):
    """
    Execute aggregation query

    Returns aggregation results
    """
    if not elasticsearch_service.enabled:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error_code": "ELASTICSEARCH_DISABLED", "message": "Elasticsearch is disabled"}
        )

    try:
        result = await elasticsearch_service.aggregate(
            index=request.index,
            aggregations=request.aggregations,
            query=request.query,
            size=request.size
        )

        return {
            "status": "success",
            "index": request.index,
            "took": result.get("took", 0),
            "timed_out": result.get("timed_out", False),
            "aggregations": result.get("aggregations", {}),
            "hits_count": len(result.get("hits", {}).get("hits", []))
        }

    except Exception as e:
        logger.error(f"Aggregation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error_code": "AGGREGATION_FAILED", "message": str(e)}
        )
