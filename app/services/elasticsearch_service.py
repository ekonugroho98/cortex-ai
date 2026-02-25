"""
Elasticsearch Service - Secure connection and query execution
Uses subprocess to call curl for maximum compatibility and security
"""
from loguru import logger
from typing import Dict, Any, List, Optional
import json
import asyncio
from app.config import settings
import subprocess


class ElasticsearchService:
    """
    Elasticsearch service using subprocess curl for secure connection
    Credentials are read from environment variables only
    """

    def __init__(self):
        """Initialize Elasticsearch service with configuration from settings"""
        self.enabled = settings.elasticsearch_enabled
        self.host = settings.elasticsearch_host
        self.port = settings.elasticsearch_port
        self.scheme = settings.elasticsearch_scheme
        self.user = settings.elasticsearch_user
        self.password = settings.elasticsearch_password
        self.verify_certs = settings.elasticsearch_verify_certs
        self.max_retries = settings.elasticsearch_max_retries
        self.timeout = settings.elasticsearch_timeout

        # Build base URL
        self.base_url = f"{self.scheme}://{self.host}:{self.port}"

        if self.enabled:
            logger.info(f"Elasticsearch service initialized: {self.host}:{self.port}")
        else:
            logger.warning("Elasticsearch service is disabled")

    def _build_curl_command(
        self,
        endpoint: str = "/",
        method: str = "GET",
        data: Optional[Dict[str, Any]] = None,
        query_params: Optional[Dict[str, str]] = None
    ) -> List[str]:
        """
        Build curl command with authentication

        Args:
            endpoint: Elasticsearch endpoint (e.g., /, _search, _cat/indices)
            method: HTTP method (GET, POST, PUT, DELETE)
            data: Request body for POST/PUT
            query_params: URL query parameters

        Returns:
            List of command arguments for subprocess
        """
        cmd = [
            "curl",
            "-s",  # Silent mode
            "-X", method,
            f"{self.base_url}{endpoint}"
        ]

        # Add authentication
        if self.user and self.password:
            cmd.extend(["-u", f"{self.user}:{self.password}"])

        # Add query parameters
        if query_params:
            query_string = "&".join([f"{k}={v}" for k, v in query_params.items()])
            cmd[-1] = f"{self.base_url}{endpoint}?{query_string}"

        # Add request body
        if data:
            cmd.extend(["-H", "Content-Type: application/json"])
            cmd.extend(["-d", json.dumps(data)])

        # Add timeout
        cmd.extend(["--max-time", str(self.timeout)])

        return cmd

    async def _execute_curl_async(self, cmd: List[str]) -> Dict[str, Any]:
        """
        Execute curl command asynchronously

        Args:
            cmd: Curl command as list of arguments

        Returns:
            Parsed JSON response

        Raises:
            RuntimeError: If command fails
        """
        try:
            logger.debug(f"Executing curl command: {' '.join(cmd[:3])}...")  # Log only first parts for security

            # Run subprocess in executor
            loop = asyncio.get_event_loop()
            process = await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout
                )
            )

            if process.returncode != 0:
                error_msg = process.stderr.strip() or "Unknown error"
                logger.error(f"Curl command failed: {error_msg}")
                raise RuntimeError(f"Elasticsearch query failed: {error_msg}")

            # Parse JSON response
            response = json.loads(process.stdout)
            return response

        except subprocess.TimeoutExpired:
            logger.error(f"Elasticsearch query timeout after {self.timeout}s")
            raise RuntimeError(f"Elasticsearch query timeout")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Elasticsearch response: {e}")
            logger.error(f"Raw response: {process.stdout[:500]}")
            raise RuntimeError(f"Invalid JSON response from Elasticsearch")
        except Exception as e:
            logger.error(f"Elasticsearch query error: {e}")
            raise RuntimeError(f"Elasticsearch query failed: {str(e)}")

    async def test_connection(self) -> bool:
        """
        Test Elasticsearch connection

        Returns:
            True if connection successful, False otherwise
        """
        if not self.enabled:
            logger.warning("Elasticsearch is disabled, skipping connection test")
            return False

        try:
            cmd = self._build_curl_command(endpoint="/")
            response = await self._execute_curl_async(cmd)

            if "name" in response and "cluster_name" in response:
                logger.info(f"✓ Elasticsearch connection successful: {response['name']} ({response['cluster_name']})")
                return True
            else:
                logger.warning("Elasticsearch response format unexpected")
                return False

        except Exception as e:
            logger.error(f"✗ Elasticsearch connection failed: {e}")
            return False

    async def get_cluster_info(self) -> Dict[str, Any]:
        """
        Get cluster information

        Returns:
            Cluster info dictionary
        """
        cmd = self._build_curl_command(endpoint="/")
        return await self._execute_curl_async(cmd)

    async def get_cluster_health(self) -> Dict[str, Any]:
        """
        Get cluster health status

        Returns:
            Cluster health dictionary
        """
        cmd = self._build_curl_command(endpoint="/_cluster/health")
        return await self._execute_curl_async(cmd)

    async def list_indices(self) -> List[Dict[str, Any]]:
        """
        List all indices with basic information

        Returns:
            List of index information
        """
        cmd = self._build_curl_command(
            endpoint="/_cat/indices",
            query_params={"format": "json", "h": "index,health,status,docs.count,store.size,pri.store.size"}
        )
        return await self._execute_curl_async(cmd)

    async def get_index_info(self, index_name: str) -> Dict[str, Any]:
        """
        Get detailed index information

        Args:
            index_name: Name of the index

        Returns:
            Index information dictionary
        """
        cmd = self._build_curl_command(endpoint=f"/{index_name}")
        return await self._execute_curl_async(cmd)

    async def search(
        self,
        index: str,
        query: Optional[Dict[str, Any]] = None,
        size: int = 10,
        from_: int = 0,
        sort: Optional[List[str]] = None,
        _source: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Execute search query

        Args:
            index: Index name or pattern (e.g., logs-*, my-index)
            query: Elasticsearch query DSL
            size: Number of results to return
            from_: Starting offset
            sort: Sort fields (e.g., ["@timestamp:desc"])
            _source: Fields to return

        Returns:
            Search response with hits
        """
        # Build search body
        body = {}

        if query:
            body["query"] = query
        else:
            body["query"] = {"match_all": {}}

        body["size"] = size
        body["from"] = from_

        if sort:
            body["sort"] = sort

        if _source:
            body["_source"] = _source

        cmd = self._build_curl_command(
            endpoint=f"/{index}/_search",
            method="POST",
            data=body
        )

        return await self._execute_curl_async(cmd)

    async def count(
        self,
        index: str,
        query: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Count documents matching query

        Args:
            index: Index name or pattern
            query: Elasticsearch query DSL

        Returns:
            Count response
        """
        body = {"query": query} if query else {}

        cmd = self._build_curl_command(
            endpoint=f"/{index}/_count",
            method="POST",
            data=body
        )

        return await self._execute_curl_async(cmd)

    async def get_mapping(self, index: str) -> Dict[str, Any]:
        """
        Get index mapping

        Args:
            index: Index name or pattern

        Returns:
            Mapping dictionary
        """
        cmd = self._build_curl_command(endpoint=f"/{index}/_mapping")
        return await self._execute_curl_async(cmd)

    async def aggregate(
        self,
        index: str,
        aggregations: Dict[str, Any],
        query: Optional[Dict[str, Any]] = None,
        size: int = 0
    ) -> Dict[str, Any]:
        """
        Execute aggregation query

        Args:
            index: Index name or pattern
            aggregations: Aggregation DSL
            query: Filter query (optional)
            size: Number of documents to return (0 for aggregations only)

        Returns:
            Aggregation response
        """
        body = {
            "size": size,
            "aggs": aggregations
        }

        if query:
            body["query"] = query

        cmd = self._build_curl_command(
            endpoint=f"/{index}/_search",
            method="POST",
            data=body
        )

        return await self._execute_curl_async(cmd)


# Global service instance
elasticsearch_service = ElasticsearchService()
