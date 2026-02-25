"""
Elasticsearch Agent Handler
Handles Elasticsearch-specific query agent logic
"""
from fastapi import Request, HTTPException, status
from pydantic import BaseModel
from loguru import logger
from typing import Dict, Any, Optional
import time
import hashlib

from app.services.elasticsearch_service import elasticsearch_service
from app.services.claude_cli_service import claude_cli_service
from app.utils.prompt_validator import validate_user_prompt
from app.utils.elasticsearch_prompt_validator import validate_elasticsearch_prompt
from app.utils.security import audit_logger


# Simple in-memory cache for query results (5-minute TTL)
_query_cache = {}
CACHE_TTL = 300  # 5 minutes


# Define models here to avoid circular import
class AgentRequest(BaseModel):
    """Request model for Claude AI agent"""
    prompt: str
    project_id: Optional[str] = None
    dataset_id: Optional[str] = None
    data_source: Optional[str] = None
    dry_run: bool = False
    timeout: int = 300


class AgentResponse(BaseModel):
    """Response model for Claude AI agent"""
    status: str
    prompt: str
    generated_sql: Optional[str] = None
    execution_result: Optional[Dict[str, Any]] = None
    agent_metadata: Dict[str, Any]
    reasoning: Optional[str] = None
    answer: Optional[str] = None  # AI-generated answer/summary for issue investigation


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

    # Check cache first (only for dry_run=False)
    cache_key = None
    if not request.dry_run:
        # Create cache key from prompt
        cache_key = hashlib.md5(request.prompt.encode()).hexdigest()[:16]
        current_time = time.time()

        # Check if cached result exists and is fresh
        if cache_key in _query_cache:
            cached_result, cached_time = _query_cache[cache_key]
            if current_time - cached_time < CACHE_TTL:
                logger.info(f"Cache hit for query: {cache_key}")
                duration_ms = int((time.time() - start_time) * 1000)

                return AgentResponse(
                    status="success",
                    prompt=request.prompt,
                    generated_sql=None,
                    execution_result=cached_result["execution_result"],
                    agent_metadata={
                        "data_source": "elasticsearch",
                        "method": "claude-code-cli",
                        "workspace": "cached",
                        "cache_hit": True,
                        "cache_age_seconds": int(current_time - cached_time),
                        "prompt_validation": "passed",
                        "answer_generated": cached_result.get("answer") is not None
                    },
                    reasoning=cached_result.get("reasoning", ""),
                    answer=cached_result.get("answer")
                )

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
                generated_sql="",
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

        # Extract generated query and index pattern
        generated_query = claude_result["parsed_content"].get("elasticsearch_query")

        if not generated_query:
            # Try to extract from code_blocks (JSON format from Claude CLI)
            code_blocks = claude_result["parsed_content"].get("code_blocks", [])
            for block in code_blocks:
                if block.get("lang") == "json":
                    try:
                        import json
                        query_json = json.loads(block["code"])
                        if "query" in query_json or "index_pattern" in query_json:
                            generated_query = query_json
                            break
                    except:
                        pass

        if not generated_query:
            # Try to extract from sql_query field (backward compatibility)
            generated_query = claude_result["parsed_content"].get("sql_query")

        if not generated_query:
            logger.warning("Claude did not generate Elasticsearch query, using simple match_all")
            # Default to simple match_all query
            generated_query = {"query": {"match_all": {}}}

        # Extract index pattern from Claude's response (determined dynamically)
        index_pattern = generated_query.get("index_pattern", "hc-upg-k8s-prd-*")

        logger.info(f"Generated Elasticsearch query for index: {index_pattern}")
        logger.info(f"Query: {str(generated_query)[:200]}...")

        # Execute query if not dry run
        execution_result = None

        if not request.dry_run:
            logger.info(f"Executing Elasticsearch query on index pattern: {index_pattern}")

            # Handle sort parameter - convert to list if needed
            sort_param = generated_query.get("sort")
            if isinstance(sort_param, list):
                # ES expects sort as list of strings or dicts
                pass  # Already in correct format
            elif isinstance(sort_param, str):
                sort_param = [sort_param]

            execution_result = await elasticsearch_service.search(
                index=index_pattern,
                query=generated_query.get("query") if isinstance(generated_query, dict) else None,
                size=generated_query.get("size", 10),
                sort=sort_param,
                _source=generated_query.get("_source")
            )
        else:
            logger.info("Dry run - skipping execution")

        # Build response
        duration_ms = int((time.time() - start_time) * 1000)

        # Generate AI answer/summary from the results
        answer = None
        if execution_result and not request.dry_run:
            logger.info("Generating AI answer from Elasticsearch results...")
            answer = await _generate_answer_from_results(
                prompt=request.prompt,
                execution_result=execution_result,
                claude_workspace=claude_result["workspace"]
            )

        # Store in cache if not dry run
        if cache_key and not request.dry_run:
            _query_cache[cache_key] = ({
                "execution_result": execution_result,
                "reasoning": claude_result["parsed_content"].get("text", "")[:500],
                "answer": answer
            }, time.time())
            logger.info(f"Stored result in cache: {cache_key}")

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
                "prompt_validation": "passed",
                "answer_generated": answer is not None
            },
            reasoning=claude_result["parsed_content"].get("text", "")[:500],
            answer=answer
        )

    except HTTPException:
        # Re-raise HTTP exceptions (validation errors, etc)
        raise
    except Exception as e:
        logger.error(f"Elasticsearch query failed: {e}", exc_info=True)
        duration_ms = int((time.time() - start_time) * 1000)
        audit_logger.log_ai_agent_request(
            prompt=request.prompt,
            api_key=api_key,
            generated_sql="",
            validation_passed=False,
            execution_time_ms=duration_ms
        )
        # Check if exception already has a detail attribute
        if hasattr(e, 'detail') and isinstance(e.detail, dict):
            raise
        else:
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

        # Filter for specific index patterns
        allowed_patterns = ['hc-upg-k8s-prd-', 'hc-upg-k8s-staging-', 'hc-upg-k8s-dev-']
        filtered_indices = []
        for idx in indices:
            index_name = idx.get('index', '')
            # Only include indices matching allowed patterns
            if any(pattern in index_name for pattern in allowed_patterns):
                filtered_indices.append(idx)

        # Get top indices by document count from filtered
        top_indices = sorted(filtered_indices, key=lambda x: int(x.get('docs.count', 0)), reverse=True)[:10]

        return {
            "indices": top_indices,
            "total_indices": len(filtered_indices),
            "all_indices_count": len(indices),
            "allowed_patterns": allowed_patterns
        }

    except Exception as e:
        logger.error(f"Failed to gather Elasticsearch context: {e}")
        return {
            "indices": [],
            "total_indices": 0,
            "all_indices_count": 0,
            "allowed_patterns": ['hc-upg-k8s-prd-']
        }


def _build_elasticsearch_prompt(prompt: str, es_context: Dict[str, Any]) -> str:
    """Build prompt for Claude CLI to generate Elasticsearch query"""

    # Build context string
    context_lines = [
        "# Elasticsearch Context",
        f"Available indices: {es_context['total_indices']} (filtered from {es_context.get('all_indices_count', 0)} total)",
        f"Allowed index patterns: {', '.join(es_context.get('allowed_patterns', []))}",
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
    context_lines.append("Generate an Elasticsearch query based on the user request.")
    context_lines.append("")
    context_lines.append("IMPORTANT: Determine the appropriate index pattern:")
    context_lines.append("  - If user asks about 'production' or 'prod', use: hc-upg-k8s-prd-*")
    context_lines.append("  - If user asks about 'staging', use: hc-upg-k8s-staging-*")
    context_lines.append("  - If user asks about 'development' or 'dev', use: hc-upg-k8s-dev-*")
    context_lines.append("  - Default to: hc-upg-k8s-prd-* if environment not specified")
    context_lines.append("")
    context_lines.append("CRITICAL: For identifiers (order_id, user_id, transaction_id, etc):")
    context_lines.append("  - ALWAYS use 'query_string' query for better text search")
    context_lines.append("  - Search in the 'log' field (contains the full JSON log)")
    context_lines.append("  - Use simple term matching, NOT .keyword field")
    context_lines.append("")
    context_lines.append("Example for order_id search:")
    context_lines.append('  "query": {')
    context_lines.append('    "query_string": {')
    context_lines.append('      "query": "1254596699 AND (push OR HO OR handover)",')
    context_lines.append('      "fields": ["log"]')
    context_lines.append('    }')
    context_lines.append('  }')
    context_lines.append("")
    context_lines.append("Return ONLY a JSON object with this structure:")
    context_lines.append('{')
    context_lines.append('  "index_pattern": "hc-upg-k8s-prd-*",  // Choose appropriate pattern')
    context_lines.append('  "query": { ... Elasticsearch query DSL ... },')
    context_lines.append('  "size": 10  // number of results (default 10 for faster response)')
    context_lines.append('}')
    context_lines.append("")
    context_lines.append("NOTE: Do NOT include 'sort' parameter - it causes mapping errors.")

    return "\n".join(context_lines)


async def _generate_answer_from_results(
    prompt: str,
    execution_result: Dict[str, Any],
    claude_workspace: str
) -> str:
    """
    Generate AI answer/summary from Elasticsearch results

    Args:
        prompt: Original user prompt
        execution_result: Elasticsearch query results
        claude_workspace: Claude CLI workspace path

    Returns:
        AI-generated answer summarizing the results
    """
    try:
        import json

        # Extract relevant logs
        hits = execution_result.get("hits", {}).get("hits", [])
        total_hits = execution_result.get("hits", {}).get("total", {}).get("value", 0)

        if not hits:
            return "No logs found matching your query."

        # Build summary from first 10 logs (optimized for speed)
        log_samples = []
        for hit in hits[:10]:
            source = hit.get("_source", {})
            timestamp = source.get("@timestamp", "N/A")
            log_content = source.get("log", "")
            container = source.get("kubernetes", {}).get("container_name", "unknown")
            index = hit.get("_index", "unknown")

            # Parse JSON log if possible
            try:
                import re
                match = re.search(r'\{.*\}', log_content)
                if match:
                    log_json = json.loads(match.group())
                    # Extract key fields
                    log_entry = {
                        "timestamp": timestamp,
                        "container": container,
                        "index": index
                    }

                    # Add important fields from parsed log
                    for key in ["service", "method", "level", "message", "request", "response"]:
                        if key in log_json:
                            log_entry[key] = log_json[key]

                    log_samples.append(log_entry)
                else:
                    log_samples.append({
                        "timestamp": timestamp,
                        "container": container,
                        "index": index,
                        "raw_log": log_content[:200]
                    })
            except:
                log_samples.append({
                    "timestamp": timestamp,
                    "container": container,
                    "index": index,
                    "raw_log": log_content[:200] if log_content else ""
                })

        # Build analysis prompt for Claude CLI
        analysis_prompt = f"""# Pertanyaan Pengguna
{prompt}

# Ringkasan Hasil Elasticsearch
- Total logs ditemukan: {total_hits}
- Logs dianalisa: {len(log_samples)} (10 pertama untuk kecepatan)

# Contoh Logs
```json
{json.dumps(log_samples, indent=2)}
```

# Instruksi
PENTING: JAWAB HANYA DALAM BAHASA INDONESIA! TIDAK BOLEH ADA KATA-KATA BAHASA INGGRIS!

Analisa logs ini dan jawab pertanyaan pengguna secara langsung. Jawaban harus:
1. Ringkas dan langsung (maksimal 3-4 paragraf)
2. Mulai dengan jawaban (YA/TIDAK/DITEMUKAN/TIDAK DITEMUKAN/BERHASIL/GAGAL)
3. Berikan bukti kunci dari logs
4. Sertakan detail relevan (timestamp, nama service, status codes)
5. Jika pertanyaan tentang status/error/success, jelaskan dengan jelas

BAHASA WAJIB: Bahasa Indonesia 100%
DILARANG: Jangan gunakan bahasa Inggris sama sekali dalam jawaban
PENTING: Jawaban harus SINGKAT dan to the point. Jangan sertakan JSON logs asli."""

        # Execute via Claude CLI for analysis
        from app.services.claude_cli_service import claude_cli_service
        analysis_result = await claude_cli_service.execute_prompt(
            prompt=analysis_prompt,
            bigquery_context=None,
            timeout=60
        )

        # Extract the answer
        answer = analysis_result["parsed_content"].get("text", "").strip()

        # If answer is empty, provide fallback
        if not answer or len(answer) < 20:
            answer = f"Found {total_hits} logs. Please review the execution_result for details."

        logger.info(f"Generated AI answer: {answer[:100]}...")
        return answer

    except Exception as e:
        logger.error(f"Failed to generate answer from results: {e}", exc_info=True)
        # Fallback to simple summary
        total_hits = execution_result.get("hits", {}).get("total", {}).get("value", 0)
        return f"Found {total_hits} logs matching your query. Please review the execution_result for detailed analysis."
