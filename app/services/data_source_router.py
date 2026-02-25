"""
Data Source Router - Determines which data source to use based on user prompt
Uses Claude AI to analyze user intent and route to appropriate source
"""
from loguru import logger
from typing import Dict, Any, List, Optional, Literal
from enum import Enum

from app.config import settings


class DataSourceType(str, Enum):
    """Supported data source types"""
    BIGQUERY = "bigquery"
    ELASTICSEARCH = "elasticsearch"
    MULTIPLE = "multiple"  # Cross-source queries


class DataSourceRouter:
    """
    Routes user queries to appropriate data source based on intent analysis
    """

    # Keyword patterns for routing
    ELASTICSEARCH_KEYWORDS = [
        "logs", "error", "exception", "stack trace", "search", "text",
        "message", "timestamp", "level", "warn", "debug", "info",
        "elasticsearch", "index", "document", "hit", "aggregation",
        "recent", "last hour", "today", "yesterday",
        # Investigation/issue keywords
        "issue", "investigation", "investigate", "what happened",
        "order", "transaction", "payment", "charge", "failed", "failure",
        "order_id", "order id", "transaction_id", "payment_id",
        "check", "cek", "verifikasi", "verify", "trace", "troubleshoot"
    ]

    BIGQUERY_KEYWORDS = [
        "table", "dataset", "row", "column", "sql", "query",
        "analytics", "report", "aggregate", "sum", "count", "average",
        "bigquery", "warehouse", "data", "metrics", "kpi",
        "top", "bottom", "group by", "order by"
    ]

    def __init__(self):
        """Initialize router"""
        self.elasticsearch_enabled = settings.elasticsearch_enabled

    def analyze_intent(self, prompt: str) -> Dict[str, Any]:
        """
        Analyze user prompt to determine data source

        Args:
            prompt: User's natural language query

        Returns:
            Dictionary with detected source and confidence
        """
        prompt_lower = prompt.lower()

        # Count keyword matches
        es_score = sum(1 for kw in self.ELASTICSEARCH_KEYWORDS if kw in prompt_lower)
        bq_score = sum(1 for kw in self.BIGQUERY_KEYWORDS if kw in prompt_lower)

        # Determine winner
        if es_score > bq_score:
            source = DataSourceType.ELASTICSEARCH
            confidence = min(0.9, 0.5 + (es_score * 0.1))
        elif bq_score > es_score:
            source = DataSourceType.BIGQUERY
            confidence = min(0.9, 0.5 + (bq_score * 0.1))
        else:
            # Equal or low scores - default to BigQuery
            source = DataSourceType.BIGQUERY
            confidence = 0.3

        # Check if source is enabled
        if source == DataSourceType.ELASTICSEARCH and not self.elasticsearch_enabled:
            logger.warning("Elasticsearch detected but not enabled, falling back to BigQuery")
            source = DataSourceType.BIGQUERY
            confidence = 0.2

        result = {
            "source": source,
            "confidence": confidence,
            "es_score": es_score,
            "bq_score": bq_score,
            "reasoning": self._get_reasoning(es_score, bq_score, source)
        }

        logger.info(f"Intent analysis: {result}")
        return result

    def _get_reasoning(self, es_score: int, bq_score: int, source: DataSourceType) -> str:
        """Generate reasoning explanation"""
        if source == DataSourceType.ELASTICSEARCH:
            return f"Detected {es_score} Elasticsearch-related keywords vs {bq_score} BigQuery keywords"
        elif source == DataSourceType.BIGQUERY:
            return f"Detected {bq_score} BigQuery-related keywords vs {es_score} Elasticsearch keywords"
        else:
            return "Low confidence - defaulting to BigQuery"

    def is_elasticsearch_query(self, prompt: str) -> bool:
        """
        Quick check if query is Elasticsearch-related

        Args:
            prompt: User prompt

        Returns:
            True if appears to be Elasticsearch query
        """
        analysis = self.analyze_intent(prompt)
        return analysis["source"] == DataSourceType.ELASTICSEARCH


# Global router instance
data_source_router = DataSourceRouter()
