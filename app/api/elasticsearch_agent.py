"""
Elasticsearch Agent Handler
Handles Elasticsearch-specific query agent logic
"""
from fastapi import Request, HTTPException, status
from loguru import logger
from typing import Dict, Any
import time

from app.services.elasticsearch_service import elasticsearch_service
from app.services.claude_cli_service import claude_cli_service
from app.utils.prompt_validator import validate_user_prompt
from app.utils.elasticsearch_prompt_validator import validate_elasticsearch_prompt
from app.api.claude_agent import AgentRequest, AgentResponse
from app.utils.security import audit_logger


async def handle_elasticsearch_query(
    request: AgentRequest,
    req: Request,
    routing_info: Dict[str, Any]
) -> AgentResponse:
    """
    Handle Elasticsearch queries using Claude Code CLI

    Args:
        request: Agent request with prompt
        req: FastAPI request
        routing_info: Data source routing information

    Returns:
        AgentResponse with Elasticsearch results
    """
    start_time = time.time()
    api_key = req.headers.get("X-API-Key", "unknown")

    try:
        logger.info(f"Routing to Elasticsearch: {request.prompt[:100]}...")

        # Step 1: Validate for security patterns (injection, etc)
        logger.info("Validating prompt for security...")
        is_prompt_valid, prompt_errors = validate_user_prompt(request.prompt)

        if not is_prompt_valid:
            logger.warning(f"Prompt validation failed: {prompt_errors}")
            audit_logger.log_ai_agent_request(
                prompt=request.prompt,
                api_key=api_key,
                generated_query="",
                validation_passed=False,
                execution_time_ms=int((time.time() - start_time) * 1000)
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error_code": "INVALID_PROMPT",
                    "message": "Prompt validation failed - request appears to be unsafe",
                    "details": {"errors": prompt_errors}
                }
            )

        # Step 2: Validate Elasticsearch prompt has proper identifiers
        logger.info("Validating Elasticsearch prompt has specific identifiers...")
        is_es_valid, es_errors = validate_elasticsearch_prompt(request.prompt)

        if not is_es_valid:
            logger.warning(f"Elasticsearch prompt lacks identifiers: {request.prompt}")
            audit_logger.log_ai_agent_request(
                prompt=request.prompt,
                api_key=api_key,
                generated_query="",
                validation_passed=False,
                execution_time_ms=int((time.time() - start_time) * 1000)
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error_code": "ES_PROMPT_TOO_GENERIC",
                    "message": "Elasticsearch query requires specific identifiers for investigation",
                    "details": {"errors": es_errors}
                }
            )

        # Gather Elasticsearch context
        logger.info("Gathering Elasticsearch context...")
        es_context = await _gather_elasticsearch_context()

        # Execute prompt via Claude CLI
        logger.info("Executing prompt via Claude CLI for Elasticsearch...")
        claude_result = await claude_cli_service.execute_prompt(
            prompt=_build_elasticsearch_prompt(request.prompt, es_context),
            bigquery_context=None,  # Not using BigQuery context
            timeout=request.timeout
        )

        # Extract generated query
        generated_query = claude_result["parsed_content"].get("elasticsearch_query")

        if not generated_query:
            # Try to extract from sql_query field (backward compatibility)
            generated_query = claude_result["parsed_content"].get("sql_query")

        if not generated_query:
            logger.warning("Claude did not generate Elasticsearch query, using simple match_all")
            # Default to simple match_all query
            generated_query = {"query": {"match_all": {}}}

        logger.info(f"Generated Elasticsearch query: {str(generated_query)[:200]}...")

        # Execute query if not dry run
        execution_result = None
        index_pattern = _extract_index_pattern(request.prompt, es_context)

        if not request.dry_run:
            logger.info(f"Executing Elasticsearch query on index: {index_pattern}")
            execution_result = await elasticsearch_service.search(
                index=index_pattern,
                query=generated_query.get("query") if isinstance(generated_query, dict) else None,
                size=generated_query.get("size", 10),
                sort=generated_query.get("sort"),
                _source=generated_query.get("_source")
            )
        else:
            logger.info("Dry run - skipping execution")

        # Build response
        duration_ms = int((time.time() - start_time) * 1000)

        return AgentResponse(
            status="success",
            prompt=request.prompt,
            generated_sql=None,  # Not SQL for Elasticsearch
            execution_result=execution_result,
            agent_metadata={
                "data_source": "elasticsearch",
                "method": "claude-code-cli",
                "workspace": claude_result["workspace"],
                "raw_output_length": len(claude_result["raw_output"]),
                "routing_confidence": routing_info["confidence"],
                "routing_reasoning": routing_info["reasoning"],
                "index_pattern": index_pattern,
                "prompt_validation": "passed"
            },
            reasoning=claude_result["parsed_content"].get("text", "")[:500]
        )

    except Exception as e:
        logger.error(f"Elasticsearch query failed: {e}", exc_info=True)
        duration_ms = int((time.time() - start_time) * 1000)
        audit_logger.log_ai_agent_request(
            prompt=request.prompt,
            api_key=api_key,
            generated_query="",
            validation_passed=False,
            execution_time_ms=duration_ms
        )
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "ELASTICSEARCH_QUERY_FAILED",
                "message": str(e)
            }
        )


async def _gather_elasticsearch_context() -> Dict[str, Any]:
    """Gather Elasticsearch context (indices, mappings)"""
    try:
        # Get list of indices
        indices = await elasticsearch_service.list_indices()

        # Get top indices by document count
        top_indices = sorted(indices, key=lambda x: x.get("docs.count", 0), reverse=True)[:10]

        return {
            "indices": top_indices,
            "total_indices": len(indices)
        }

    except Exception as e:
        logger.error(f"Failed to gather Elasticsearch context: {e}")
        return {
            "indices": [],
            "total_indices": 0
        }


def _build_elasticsearch_prompt(prompt: str, es_context: Dict[str, Any]) -> str:
    """Build prompt for Claude CLI to generate Elasticsearch query"""

    # Build context string
    context_lines = [
        "# Elasticsearch Context",
        f"Available indices: {es_context['total_indices']}",
        ""
    ]

    # Add top indices
    if es_context["indices"]:
        context_lines.append("Top indices by document count:")
        for idx in es_context["indices"][:5]:
            context_lines.append(f"  - {idx.get('index', 'unknown')}: {idx.get('docs.count', 0)} docs")

    context_lines.append("")
    context_lines.append("# User Request")
    context_lines.append(prompt)
    context_lines.append("")
    context_lines.append("# Instructions")
    context_lines.append("Generate an Elasticsearch query DSL based on the user request.")
    context_lines.append("Return ONLY a JSON object with this structure:")
    context_lines.append('{')
    context_lines.append('  "query": { ... Elasticsearch query DSL ... },')
    context_lines.append('  "size": 10,  // number of results')
    context_lines.append('  "sort": ["@timestamp:desc"],  // optional sort')
    context_lines.append('  "_source": ["field1", "field2"]  // optional fields to return')
    context_lines.append('}')

    return "\n".join(context_lines)


def _extract_index_pattern(prompt: str, es_context: Dict[str, Any]) -> str:
    """
    Extract index pattern from prompt or use default

    Args:
        prompt: User prompt
        es_context: Elasticsearch context

    Returns:
        Index pattern string
    """
    prompt_lower = prompt.lower()

    # Check for specific index mentions
    if "logs-" in prompt_lower or "log" in prompt_lower:
        return "logs-*"

    if "error" in prompt_lower:
        return "*error*"

    if "application" in prompt_lower or "app" in prompt_lower:
        return "application-*"

    # Use most popular index if available
    if es_context["indices"]:
        return es_context["indices"][0].get("index", "*")

    # Default to all indices
    return "*"
