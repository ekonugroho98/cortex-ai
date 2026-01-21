"""
Elasticsearch Prompt Validator - Issue Investigation Context

Validates that Elasticsearch prompts contain specific identifiers for issue investigation.
Rejects generic prompts like "find all errors" without proper context.
"""
import re
from typing import Tuple, List, Optional
from loguru import logger


class ElasticsearchPromptValidator:
    """
    Validates Elasticsearch prompts to ensure they have proper investigation context
    """

    # Valid identifier patterns for issue investigation
    IDENTIFIER_PATTERNS = {
        'order_id': [
            r'\border[-_]?id\s*[:=]\s*[\w\-]+',  # order-id: XXX or order_id = XXX
            r'\border[-_]?id\s+[\w\-]+',  # order-id XXX
            r'\border\s+(?:number|#)?[:=]?\s*[\w\-]+',  # order #123
        ],
        'transaction_id': [
            r'\btransaction[-_]?id\s*[:=]\s*[\w\-]+',
            r'\btxn[-_]?id\s*[:=]\s*[\w\-]+',
            r'\btransaction\s+(?:number|#)?[:=]?\s*[\w\-]+',
        ],
        'user_id': [
            r'\buser[-_]?id\s*[:=]\s*[\w\-]+',
            r'\buid\s*[:=]\s*[\w\-]+',
            r'\bcustomer[-_]?id\s*[:=]\s*[\w\-]+',
        ],
        'booking_id': [
            r'\bbooking[-_]?id\s*[:=]\s*[\w\-]+',
            r'\breservation[-_]?id\s*[:=]\s*[\w\-]+',
        ],
        'invoice_id': [
            r'\binvoice[-_]?id\s*[:=]\s*[\w\-]+',
            r'\binvoice\s+(?:number|#)?[:=]?\s*[\w\-]+',
        ],
        'payment_id': [
            r'\bpayment[-_]?id\s*[:=]\s*[\w\-]+',
            r'\bpayment[-_]?ref\s*[:=]\s*[\w\-]+',
        ],
        'session_id': [
            r'\bsession[-_]?id\s*[:=]\s*[\w\-]+',
            r'\bsession\s+(?:id|token)?[:=]?\s*[\w\-]+',
        ],
        'request_id': [
            r'\brequest[-_]?id\s*[:=]\s*[\w\-]+',
            r'\bcorrelation[-_]?id\s*[:=]\s*[\w\-]+',
            r'\btrace[-_]?id\s*[:=]\s*[\w\-]+',
        ],
        'email': [
            r'\bemail\s*[:=]\s*[\w\.-]+@[\w\.-]+\.\w+',
            r'[\w\.-]+@[\w\.-]+\.\w+',  # Just email pattern
        ],
        'phone': [
            r'\bphone\s*[:=]\s*[\d\-\+\(\)\s]+',
            r'\bmobile\s*[:=]\s*[\d\-\+\(\)\s]+',
        ],
        'ip_address': [
            r'\bip\s*[:=]\s*\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',  # Just IP pattern
        ],
        'time_range': [
            r'\blast\s+\d+\s+(?:seconds?|minutes?|hours?|days?)',  # last 5 minutes
            r'\blast\s+(?:seconds?|minutes?|hours?|days?)',  # last hour, last minute (without number)
            r'\bfrom\s+\w+',  # from [time]
            r'\bsince\s+\w+',  # since [time]
            r'\bbetween\s+.+?\s+and\s+',  # between X and Y
            r'\bpast\s+\d+\s+(?:seconds?|minutes?|hours?|days?)',  # past 1 hour
            r'\bpast\s+(?:seconds?|minutes?|hours?|days?)',  # past hour (without number)
            r'\btoday\b',
            r'\byesterday\b',
            r'\bnow\s*-\s*\d+[hm]\b',  # now-1h, now-30m
            r'\bgte?\s*[:=]\s*["\']?now',  # >=:now or gte:"now-1h"
        ],
        'service_name': [
            r'\bservice\s*[:=]\s*\w+',
            r'\bapp\s*[:=]\s*\w+',
            r'\bapplication\s*[:=]\s*\w+',
            r'\bmicroservice\s*[:=]\s*\w+',
        ],
        'error_code': [
            r'\berror[-_]?code\s*[:=]\s*[\w\-]+',
            r'\bstatus[-_]?code\s*[:=]\s*\d{3}',
            r'\bhttp\s+\d{3}',  # http 500
            r'\berr\s*[:=]\s*[\w\-]+',
        ],
        'url_path': [
            r'/[a-zA-Z0-9_/-]+',  # /api/v1/users
            r'\bpath\s*[:=]\s*/[a-zA-Z0-9_/-]+',
            r'\bendpoint\s*[:=]\s*/[a-zA-Z0-9_/-]+',
        ],
        'http_method': [
            r'\b(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\b',
        ],
        'status': [
            r'\bstatus\s*[:=]\s*(success|failed|error|pending|timeout)',
            r'\bstate\s*[:=]\s*(active|inactive|blocked)',
        ],
    }

    # Generic/vague phrases that should be rejected
    VAGUE_PATTERNS = [
        r'\bfind\s+all\s+errors?\b',  # "find all errors"
        r'\bshow\s+me\s+all\s+errors?\b',  # "show me all errors"
        r'\blist\s+all\s+errors?\b',  # "list all errors"
        r'\bget\s+all\s+(logs|errors)\b',  # "get all logs/errors"
        r'\ball\s+(logs|errors?)\b',  # "all logs", "all errors"
        r'\bshow\s+(logs|errors?)\s*(?:for\s+all|without|for\s+\w+\s*$)',  # "show logs for all", "show logs without context"
        r'\bdisplay\s+all\s+',  # "display all"
        r'\bwhat\s+are\s+the\s+errors?\b',  # "what are the errors"
        r'\bany\s+errors?\b',  # "any errors"
    ]

    # Minimum requirements for Elasticsearch queries
    MIN_IDENTIFIERS = 1  # At least 1 identifier required

    def validate_elasticsearch_prompt(self, prompt: str) -> Tuple[bool, Optional[List[str]]]:
        """
        Validate Elasticsearch prompt has proper investigation context

        Args:
            prompt: User's natural language prompt

        Returns:
            (is_valid, error_messages)
            - is_valid: True if prompt has proper identifiers
            - error_messages: List of validation errors if invalid
        """
        prompt_lower = prompt.lower()

        # Check for vague/generic patterns
        vague_detected = []
        for pattern in self.VAGUE_PATTERNS:
            if re.search(pattern, prompt_lower, re.IGNORECASE):
                vague_detected.append(pattern)

        if vague_detected:
            return False, [
                "Prompt is too generic for log investigation.",
                "Please provide specific identifiers such as:",
                "  - Order ID (e.g., order-id: ABC-123)",
                "  - Transaction ID (e.g., transaction_id: TXN-456)",
                "  - User ID (e.g., user_id: 12345)",
                "  - Time range (e.g., last 1 hour, from 2024-01-21)",
                "  - Email address",
                "  - Service name (e.g., service: payment-service)",
                "  - Error code (e.g., error_code: ERR-500)",
                "",
                f"Detected vague pattern: {vague_detected[0]}",
                "Please be more specific about what you're investigating."
            ]

        # Check for at least one identifier
        found_identifiers = self._find_identifiers(prompt)

        if len(found_identifiers) < self.MIN_IDENTIFIERS:
            return False, [
                "Prompt lacks specific identifiers for investigation.",
                "Please provide at least one of:",
                "  - Order ID / Transaction ID",
                "  - User ID / Customer ID",
                "  - Email address or Phone number",
                "  - Time range (e.g., 'last 1 hour', 'from 2024-01-21 10:00')",
                "  - Service name (e.g., 'service: payment-api')",
                "  - Error code (e.g., 'error: 500', 'http 503')",
                "  - URL path or endpoint",
                "",
                "Examples of valid prompts:",
                '  - "Find errors for order-id: ABC-123"',
                '  - "Show logs for user_id: 12345 in the last hour"',
                '  - "Search logs with error_code: ERR_TIMEOUT from payment-service"',
            ]

        return True, None

    def _find_identifiers(self, prompt: str) -> List[str]:
        """
        Find all identifiers present in prompt

        Args:
            prompt: User's prompt

        Returns:
            List of identifier types found
        """
        found = []

        for identifier_type, patterns in self.IDENTIFIER_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, prompt, re.IGNORECASE):
                    found.append(identifier_type)
                    break  # Found this type, move to next

        return found


# Global validator instance
elasticsearch_prompt_validator = ElasticsearchPromptValidator()


def validate_elasticsearch_prompt(prompt: str) -> Tuple[bool, Optional[List[str]]]:
    """
    Convenience function for validating Elasticsearch prompts

    Args:
        prompt: User's prompt

    Returns:
        (is_valid, error_messages)
    """
    return elasticsearch_prompt_validator.validate_elasticsearch_prompt(prompt)
