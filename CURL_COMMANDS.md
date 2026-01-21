# CortexAI Enterprise Intelligence Platform - CURL Commands Reference

Dokumentasi lengkap curl commands untuk CortexAI API (BigQuery + Elasticsearch).

## Base URL
```
http://localhost:8001
```

## API Endpoints

---

## 1. Health Check & Service Info

### 1.1 Service Information
```bash
curl http://localhost:8001/
```

**Response:**
```json
{
  "service": "BigQuery AI Service",
  "version": "1.0.0",
  "status": "running",
  "docs": "/docs"
}
```

### 1.2 Health Check
```bash
curl http://localhost:8001/health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "bigquery_connected": true,
  "project_id": "gen-lang-client-0716506049",
  "timestamp": "2026-01-15T18:40:58.096099"
}
```

---

## 2. Datasets API

### 2.1 List All Datasets
```bash
curl http://localhost:8001/api/v1/datasets
```

**Response:**
```json
{
  "status": "success",
  "count": 1,
  "data": [
    {
      "dataset_id": "falcon_bigquery",
      "project": "gen-lang-client-0716506049",
      "location": "US",
      "tables_count": 17,
      "created_at": "2026-01-15T08:38:14.664000+00:00",
      "modified_at": "2026-01-15T08:38:14.664000+00:00"
    }
  ]
}
```

### 2.2 Get Dataset Details
```bash
curl http://localhost:8001/api/v1/datasets/falcon_bigquery
```

---

## 3. Tables API

### 3.1 List All Tables in Dataset
```bash
curl http://localhost:8001/api/v1/datasets/falcon_bigquery/tables
```

**Response:**
```json
{
  "status": "success",
  "dataset_id": "falcon_bigquery",
  "count": 17,
  "data": [
    {
      "table_id": "appstore_ratings",
      "dataset_id": "falcon_bigquery",
      "project": "gen-lang-client-0716506049",
      "table_type": "TABLE",
      "num_rows": 60,
      "num_bytes": 4860,
      "created_at": "2026-01-15T11:28:46.749000+00:00",
      "modified_at": "2026-01-15T11:28:46.749000+00:00",
      "full_table_id": "gen-lang-client-0716506049.falcon_bigquery.appstore_ratings"
    }
  ]
}
```

### 3.2 Get Table Schema (Basic Info)
```bash
curl http://localhost:8001/api/v1/datasets/falcon_bigquery/tables/appstore_ratings
```

---

## 4. Direct SQL Query API

### 4.1 Execute Direct SQL Query
```bash
curl -X POST http://localhost:8001/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "sql": "SELECT * FROM `gen-lang-client-0716506049.falcon_bigquery.appstore_ratings` LIMIT 10",
    "dry_run": false
  }'
```

### 4.2 Dry Run Query (Validate Only)
```bash
curl -X POST http://localhost:8001/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "sql": "SELECT COUNT(*) FROM `gen-lang-client-0716506049.falcon_bigquery.appstore_ratings`",
    "dry_run": true
  }'
```

---

## 5. Claude AI Agent API ⭐ (Unified Multi-Source)

**IMPORTANT**: This is a **unified endpoint** that automatically routes to BigQuery or Elasticsearch based on your prompt!

### 5.1 Auto-Routing Query (BigQuery vs Elasticsearch)
```bash
# The AI will detect which data source to use based on keywords in your prompt

# Example 1: Analytics query → Routes to BigQuery
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me top 10 app ratings",
    "dry_run": false
  }'

# Example 2: Logs query → Routes to Elasticsearch
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Find all errors in the last hour",
    "dry_run": false
  }'
```

**How Routing Works:**
- **BigQuery keywords**: table, dataset, analytics, report, aggregate, sql, query, metrics, kpi
- **Elasticsearch keywords**: logs, error, exception, search, timestamp, recent, message, level, warn

### 5.2 Force Specific Data Source
```bash
# Override auto-detection and force BigQuery
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Search for errors",
    "data_source": "bigquery",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'

# Override auto-detection and force Elasticsearch
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me analytics data",
    "data_source": "elasticsearch",
    "dry_run": false
  }'
```

### 5.3 BigQuery Analytics Examples
```bash
# Top N queries
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me top 10 users by revenue",
    "dataset_id": "analytics",
    "dry_run": false
  }'

# Aggregation
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Count records grouped by rating",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'

# Get schema
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me the complete schema of appstore_ratings table",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 5.4 Elasticsearch Logs Examples ⚠️ **Requires Specific Identifiers**

**IMPORTANT**: Elasticsearch queries MUST include specific identifiers. Generic queries like "find all errors" will be rejected.

**❌ REJECTED - Too Generic:**
```bash
# These will be REJECTED with error ES_PROMPT_TOO_GENERIC
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Find all errors"}'

curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Show me all logs"}'
```

**Error Response:**
```json
{
  "detail": {
    "error_code": "ES_PROMPT_TOO_GENERIC",
    "message": "Elasticsearch query requires specific identifiers for investigation",
    "details": {
      "errors": [
        "Prompt is too generic for log investigation.",
        "Please provide specific identifiers such as:",
        "  - Order ID (e.g., order-id: ABC-123)",
        "  - Transaction ID (e.g., transaction_id: TXN-456)",
        "  - User ID (e.g., user_id: 12345)",
        "  - Time range (e.g., last 1 hour, from 2024-01-21)",
        "  - Email address",
        "  - Service name (e.g., service: payment-service)",
        "  - Error code (e.g., error_code: ERR-500)"
      ]
    }
  }
}
```

**✅ ACCEPTED - With Identifiers:**
```bash
# WITH Order ID
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Find errors for order-id: ABC-12345",
    "dry_run": false
  }'

# WITH User ID + Time range
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show logs for user_id: 12345 in the last hour",
    "dry_run": false
  }'

# WITH Service name + Error code
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Search logs with error_code: ERR_TIMEOUT from payment-service",
    "dry_run": false
  }'

# WITH Email address
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Find errors for email: user@example.com since yesterday",
    "dry_run": false
  }'

# WITH Transaction ID
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show logs for transaction_id: TXN-2024-001",
    "dry_run": false
  }'

# WITH Time range only (minimum acceptable)
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Find errors from payment-service in the last 30 minutes",
    "dry_run": false
  }'
```

**Valid Identifiers for Elasticsearch Queries:**
- **Order/Business IDs**: `order-id: XXX`, `transaction_id: XXX`, `booking_id: XXX`, `invoice_id: XXX`
- **User IDs**: `user_id: XXX`, `customer_id: XXX`, `uid: XXX`
- **Contact Info**: `email: user@example.com`, `phone: +62123456789`
- **Time Ranges**: `last 1 hour`, `from 2024-01-21`, `since yesterday`, `now-1h`
- **Service Context**: `service: payment-api`, `app: user-service`
- **Error Codes**: `error_code: ERR-500`, `status: 503`, `http 404`
- **Technical IDs**: `request_id: abc-123`, `trace_id: xyz-789`, `session_id: sess-001`
- **Network**: `ip: 192.168.1.1`
- **API Context**: `path: /api/v1/payments`, `method: POST`

### 5.5 Dry Run (Generate Query Only)
```bash
# BigQuery - generates SQL
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Count total records in appstore_ratings",
    "dataset_id": "falcon_bigquery",
    "dry_run": true
  }'

# Elasticsearch - generates query DSL
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Find errors in production logs",
    "dry_run": true
  }'
```

### 5.6 Response with Routing Information
```json
{
  "status": "success",
  "prompt": "Show me recent errors",
  "data_source": "elasticsearch",
  "generated_sql": null,
  "execution_result": {
    "took": 15,
    "hits": [{...}]
  },
  "agent_metadata": {
    "data_source": "elasticsearch",
    "routing_confidence": 0.9,
    "routing_reasoning": "Detected 3 Elasticsearch-related keywords vs 0 BigQuery keywords",
    "method": "claude-code-cli",
    "index_pattern": "logs-*"
  },
  "reasoning": "I'll search for recent errors in Elasticsearch logs..."
}
```

### 5.7 Query with Custom Timeout
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Analyze all data from the largest table",
    "dataset_id": "falcon_bigquery",
    "timeout": 600,
    "dry_run": false
  }'
```

### 5.4 Get Table Schema via Agent
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me the complete schema of appstore_ratings table including all columns and data types",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 5.5 Get All Tables Schema in Dataset
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me schema of all tables in falcon_bigquery dataset",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 5.6 Aggregation Query
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Count records grouped by rating",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 5.7 Query with Project ID
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "List all datasets",
    "project_id": "gen-lang-client-0716506049",
    "dry_run": false
  }'
```

### 5.8 Get Query Cost Estimate
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me all data from the largest table",
    "dataset_id": "falcon_bigquery",
    "dry_run": true
  }'
```

---

## 6. WebSocket API ⭐ NEW

### 6.1 WebSocket Connection for Real-time Interaction
```bash
# Using websocat (recommended)
websocat ws://localhost:8001/ws/agent

# Using wscat
wscat -c ws://localhost:8001/ws/agent
```

### 6.2 Send Prompt via WebSocket
```json
{
  "type": "prompt",
  "prompt": "Show me top 10 app ratings"
}
```

### 6.3 Configure Session Context
```json
{
  "type": "configure",
  "project_id": "gen-lang-client-0716506049",
  "dataset_id": "falcon_bigquery"
}
```

### 6.4 Heartbeat/Ping
```json
{
  "type": "ping"
}
```

### 6.5 WebSocket Response Examples
**Success Response:**
```json
{
  "type": "response",
  "prompt": "Show me top 10 app ratings",
  "generated_sql": "SELECT app_name, rating FROM ...",
  "reasoning": "To get the top 10 app ratings...",
  "metadata": {
    "model": "glm-4.7",
    "workspace": "claude-workspace/bigquery_context"
  }
}
```

**Status Update:**
```json
{
  "type": "status",
  "message": "Processing your request..."
}
```

**Error Response:**
```json
{
  "type": "error",
  "message": "Error details here"
}
```

---

## 7. Security & Production Features ⭐ NEW

### 7.1 PII/PHI Detection
The API automatically detects and blocks requests for sensitive data:

**Blocked Request Example:**
```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me all user emails and phone numbers",
    "dataset_id": "falcon_bigquery"
  }'
```

**Error Response:**
```json
{
  "detail": {
    "error_code": "PII_DETECTED",
    "message": "Cannot query sensitive data (PII/PHI) via AI agent. Please use direct SQL query with proper authorization.",
    "details": {
      "detected_keywords": ["email", "phone"]
    }
  }
}
```

### 7.2 Prompt Validation
The API validates prompts against 30+ dangerous patterns including:
- SQL injection attempts
- Schema manipulation commands
- System queries
- Data deletion requests
- Credential queries

**Invalid Prompt Response:**
```json
{
  "detail": {
    "error_code": "INVALID_PROMPT",
    "message": "Prompt validation failed - request appears to be unsafe or not data-related",
    "details": {
      "errors": ["Contains potentially dangerous pattern"]
    }
  }
}
```

### 7.3 SQL Validation
All generated SQL is validated to ensure:
- **SELECT only** - No INSERT, UPDATE, DELETE, DROP
- No harmful UNION operations
- No comment-based injection
- No statement chaining

**Invalid SQL Response:**
```json
{
  "detail": {
    "error_code": "CLAUDE_GENERATED_INVALID_SQL",
    "message": "Claude AI generated invalid SQL query",
    "details": {
      "errors": ["Only SELECT queries are allowed"],
      "sql": "DROP TABLE..."
    }
  }
}
```

### 7.4 Cost Tracking & Limits
The API tracks query costs and enforces limits per API key:
- Automatic cost calculation based on bytes processed
- Configurable cost limits per API key
- Automatic blocking when limits exceeded

**Cost Limit Exceeded Response:**
```json
{
  "detail": {
    "error_code": "COST_LIMIT_EXCEEDED",
    "message": "Query cost limit exceeded. Maximum: $10.00, This query: $15.00"
  }
}
```

### 7.5 Data Masking
Sensitive columns are automatically masked in query results:
- Email addresses
- Phone numbers
- SSN/tax IDs
- Credit card numbers
- Address information

**Example Masked Data:**
```json
{
  "email": "u***@example.com",
  "phone": "***-***-1234",
  "ssn": "***-**-****"
}
```

### 7.6 Authentication
Use API key via header for authenticated requests:

```bash
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key-here" \
  -d '{
    "prompt": "Show me top 10 app ratings",
    "dataset_id": "falcon_bigquery"
  }'
```

---

## Request Parameters Reference

### AgentRequest Parameters

| Parameter | Type | Required | Description | Example |
|-----------|------|----------|-------------|---------|
| `prompt` | string | Yes | Natural language prompt | "Show me top 10 users" |
| `dataset_id` | string | No | Dataset ID to focus on | "falcon_bigquery" |
| `project_id` | string | No | GCP Project ID | "gen-lang-client-0716506049" |
| `dry_run` | boolean | No | Generate SQL without executing | false |
| `timeout` | integer | No | Agent timeout in seconds (10-600) | 300 |

---

## Response Format

### Success Response (Agent)
```json
{
  "status": "success",
  "prompt": "Show me top 10 app ratings",
  "generated_sql": "SELECT app_name, rating FROM ...",
  "execution_result": {
    "metadata": {
      "job_id": "ca492049-31b1-44ce-abd2-c4b03ce78ac6",
      "total_rows_processed": 2,
      "total_bytes_processed": 2220,
      "bytes_billed": 10485760,
      "cache_hit": false,
      "execution_time_ms": 1200,
      "slot_time_ms": 30
    },
    "data": [
      {
        "app_name": "mybb",
        "rating": 4.5
      }
    ],
    "row_count": 10,
    "columns": ["app_name", "rating"]
  },
  "agent_metadata": {
    "model": "glm-4.7",
    "method": "claude-code-cli",
    "workspace": "claude-workspace/bigquery_context",
    "raw_output_length": 190,
    "pii_check": "passed",
    "prompt_validation": "passed",
    "sql_validation": "passed",
    "cost_tracking": "enabled",
    "data_masking": "applied"
  },
  "reasoning": "Explanation from Claude AI..."
}
```

#### Agent Metadata Fields

| Field | Description |
|-------|-------------|
| `model` | AI model used |
| `method` | Method used (claude-code-cli) |
| `workspace` | Claude workspace path |
| `raw_output_length` | Length of raw AI output |
| `pii_check` | PII detection status (passed/bypassed) |
| `prompt_validation` | Prompt validation status (passed/failed) |
| `sql_validation` | SQL validation status (passed/failed) |
| `cost_tracking` | Whether cost tracking was enabled |
| `data_masking` | Whether data masking was applied |

### Error Response

#### Generic Error Format
```json
{
  "detail": {
    "error_code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {
      "additional_info": "Optional additional details"
    }
  }
}
```

#### Common Error Codes

| Error Code | HTTP Status | Description |
|------------|-------------|-------------|
| `PII_DETECTED` | 403 | Request contains PII/PHI keywords |
| `INVALID_PROMPT` | 400 | Prompt validation failed |
| `CLAUDE_NO_SQL` | 500 | No SQL query generated |
| `CLAUDE_GENERATED_INVALID_SQL` | 500 | Generated SQL failed validation |
| `COST_LIMIT_EXCEEDED` | 429 | Query cost limit exceeded |
| `CLAUDE_TIMEOUT` | 504 | Claude AI agent timeout |
| `CLAUDE_UNAVAILABLE` | 503 | Claude Code CLI unavailable |
| `AGENT_ERROR` | 500 | Generic agent error |

#### Error Examples

**PII Detected (403):**
```json
{
  "detail": {
    "error_code": "PII_DETECTED",
    "message": "Cannot query sensitive data (PII/PHI) via AI agent. Please use direct SQL query with proper authorization.",
    "details": {
      "detected_keywords": ["email", "phone", "ssn"]
    }
  }
}
```

**Invalid Prompt (400):**
```json
{
  "detail": {
    "error_code": "INVALID_PROMPT",
    "message": "Prompt validation failed - request appears to be unsafe or not data-related",
    "details": {
      "errors": ["Contains DROP TABLE pattern", "Contains DELETE statement pattern"]
    }
  }
}
```

**Claude Timeout (504):**
```json
{
  "detail": {
    "error_code": "CLAUDE_TIMEOUT",
    "message": "Claude AI agent timed out"
  }
}
```

**Claude Unavailable (503):**
```json
{
  "detail": {
    "error_code": "CLAUDE_UNAVAILABLE",
    "message": "Claude Code CLI is not available"
  }
}
```

**Cost Limit Exceeded (429):**
```json
{
  "detail": {
    "error_code": "COST_LIMIT_EXCEEDED",
    "message": "Query cost limit exceeded. Maximum: $10.00, This query: $15.00"
  }
}
```

---

## Tips & Best Practices

### 1. Security First ⭐
```bash
# Always use dry_run first to validate
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Your prompt here",
    "dataset_id": "falcon_bigquery",
    "dry_run": true
  }'

# Then execute if validation passes
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Your prompt here",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 2. Use `dry_run: true` for Testing
```bash
# Test query without executing
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Your prompt here",
    "dataset_id": "falcon_bigquery",
    "dry_run": true
  }'
```

### 2. Adjust Timeout for Complex Queries
```bash
# Increase timeout for heavy queries
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Complex analytical query",
    "dataset_id": "falcon_bigquery",
    "timeout": 600,
    "dry_run": false
  }'
```

### 3. Monitor Query Costs
```bash
# Use dry_run to estimate costs before execution
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Complex analytical query",
    "dataset_id": "falcon_bigquery",
    "dry_run": true
  }'

# Check agent_metadata for cost tracking info
```

### 4. Check Schema Before Querying
```bash
# Get table schema first
curl http://localhost:8001/api/v1/datasets/falcon_bigquery/tables

# Or use agent to get detailed schema
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me schema of TABLE_NAME",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 5. Pretty Print JSON Response
```bash
# Use python3 or jq for pretty output
curl -s http://localhost:8001/api/v1/datasets | python3 -m json.tool
curl -s http://localhost:8001/api/v1/datasets | jq
```

---

## Common Use Cases

### 1. Quick Data Exploration
```bash
# List all datasets
curl http://localhost:8001/api/v1/datasets

# List tables in dataset
curl http://localhost:8001/api/v1/datasets/falcon_bigquery/tables

# Get sample data
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me 10 sample records",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 2. Data Analysis
```bash
# Aggregation queries
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Count records grouped by category",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

### 4. Schema Discovery
```bash
# Get complete table schema
curl -X POST http://localhost:8001/api/v1/query-agent \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Show me the complete schema of TABLE_NAME",
    "dataset_id": "falcon_bigquery",
    "dry_run": false
  }'
```

---

## Available Tables in falcon_bigquery Dataset

Based on the current dataset, the following tables are available:

- `appstore_ratings` - App ratings and reviews data
- `availability` - Vehicle availability data
- `bluebird_knowledge` - Knowledge base Q&A
- `complaints` - Customer complaints
- `driver_policies` - Policy information
- ... and 12 more tables

---

## Error Handling

### Common Errors and Solutions

#### 1. BigQuery Connection Error
```json
{
  "detail": "BigQuery connection failed"
}
```
**Solution:** Check credentials and BigQuery API access

#### 2. No SQL Generated
```json
{
  "detail": {
    "error_code": "CLAUDE_NO_SQL",
    "message": "Claude AI did not generate a SQL query"
  }
}
```
**Solution:** Refine your prompt or check if the table/columns exist

#### 3. Invalid Query
```json
{
  "detail": {
    "error_code": "AGENT_ERROR",
    "message": "Agent request failed",
    "details": {
      "error": "400 Unrecognized name: column_name"
    }
  }
}
```
**Solution:** Check column names in the schema, use `keys` parameter to specify correct columns

---

## Interactive API Documentation

For interactive API documentation with Swagger UI:
```
http://localhost:8001/docs
```

For ReDoc documentation:
```
http://localhost:8001/redoc
```

---

## Support

For issues and questions:
- Check API documentation at `/docs`
- Review error messages in response
- Verify dataset_id and table names
- Use `dry_run: true` to test queries before execution

---

## 8. Elasticsearch API ⭐ NEW (Phase 2)

### 8.1 Elasticsearch Health Check
```bash
curl http://localhost:8001/api/v1/elasticsearch/health
```

**Response:**
```json
{
  "status": "healthy",
  "elasticsearch_connected": true,
  "cluster_name": "elasticsearch",
  "cluster_status": "green",
  "number_of_nodes": 1,
  "active_shards": 15,
  "endpoint": "http://172.20.90.117:9200"
}
```

### 8.2 Get Cluster Information
```bash
curl http://localhost:8001/api/v1/elasticsearch/cluster/info
```

**Response:**
```json
{
  "status": "success",
  "name": "node-master-1",
  "cluster_name": "elasticsearch",
  "version": {
    "number": "7.17.28",
    "build_flavor": "default",
    "build_type": "deb"
  },
  "tagline": "You Know, for Search"
}
```

### 8.3 Get Cluster Health Details
```bash
curl http://localhost:8001/api/v1/elasticsearch/cluster/health
```

**Response:**
```json
{
  "status": "success",
  "cluster_name": "elasticsearch",
  "status_code": "green",
  "number_of_nodes": 1,
  "active_shards": 15,
  "relocating_shards": 0,
  "initializing_shards": 0,
  "unassigned_shards": 0
}
```

### 8.4 List All Indices
```bash
curl http://localhost:8001/api/v1/elasticsearch/indices
```

**Response:**
```json
{
  "status": "success",
  "count": 3,
  "indices": [
    {
      "index": "logs-2026-01-21",
      "health": "green",
      "status": "open",
      "docs_count": 15234,
      "store_size": "15.2mb",
      "pri_store_size": "15.2mb"
    },
    {
      "index": "application-errors",
      "health": "yellow",
      "status": "open",
      "docs_count": 450,
      "store_size": "2.1mb",
      "pri_store_size": "2.1mb"
    }
  ]
}
```

### 8.5 Get Index Details
```bash
curl http://localhost:8001/api/v1/elasticsearch/indices/logs-2026-01-21
```

**Response:**
```json
{
  "status": "success",
  "index": "logs-2026-01-21",
  "info": {
    "settings": {
      "index": {
        "creation_date": "1642780800000",
        "number_of_shards": "1",
        "number_of_replicas": "1"
      }
    }
  },
  "mapping": {
    "properties": {
      "@timestamp": {"type": "date"},
      "level": {"type": "keyword"},
      "message": {"type": "text"},
      "service": {"type": "keyword"}
    }
  }
}
```

### 8.6 Search Documents (Basic)
```bash
curl -X POST http://localhost:8001/api/v1/elasticsearch/search \
  -H "Content-Type: application/json" \
  -d '{
    "index": "logs-*",
    "size": 10
  }'
```

### 8.7 Search Documents (With Query)
```bash
curl -X POST http://localhost:8001/api/v1/elasticsearch/search \
  -H "Content-Type: application/json" \
  -d '{
    "index": "logs-*",
    "query": {
      "bool": {
        "must": [
          {"match": {"level": "ERROR"}},
          {"range": {"@timestamp": {"gte": "now-1h"}}}
        ]
      }
    },
    "size": 20,
    "sort": ["@timestamp:desc"]
  }'
```

**Response:**
```json
{
  "status": "success",
  "index": "logs-*",
  "took": 15,
  "timed_out": false,
  "total_hits": 152,
  "max_score": 1.5,
  "hits": [
    {
      "_id": "abc123",
      "_score": 1.5,
      "_index": "logs-2026-01-21",
      "_source": {
        "@timestamp": "2026-01-21T10:30:00Z",
        "level": "ERROR",
        "message": "Database connection failed",
        "service": "payment-service"
      }
    }
  ]
}
```

### 8.8 Search with Specific Fields
```bash
curl -X POST http://localhost:8001/api/v1/elasticsearch/search \
  -H "Content-Type: application/json" \
  -d '{
    "index": "application-errors",
    "query": {
      "match_all": {}
    },
    "_source": ["timestamp", "level", "message", "service"],
    "size": 5
  }'
```

### 8.9 Count Documents
```bash
curl -X POST http://localhost:8001/api/v1/elasticsearch/count \
  -H "Content-Type: application/json" \
  -d '{
    "index": "logs-*",
    "query": {
      "term": {"level": "ERROR"}
    }
  }'
```

**Response:**
```json
{
  "status": "success",
  "index": "logs-*",
  "count": 450,
  "query": {
    "term": {"level": "ERROR"}
  }
}
```

### 8.10 Aggregate Documents (Statistics)
```bash
curl -X POST http://localhost:8001/api/v1/elasticsearch/aggregate \
  -H "Content-Type: application/json" \
  -d '{
    "index": "logs-*",
    "query": {
      "range": {"@timestamp": {"gte": "now-24h"}}
    },
    "aggregations": {
      "errors_by_service": {
        "terms": {
          "field": "service.keyword",
          "size": 10
        }
      },
      "error_levels": {
        "terms": {
          "field": "level.keyword"
        }
      }
    },
    "size": 0
  }'
```

**Response:**
```json
{
  "status": "success",
  "index": "logs-*",
  "took": 25,
  "timed_out": false,
  "aggregations": {
    "errors_by_service": {
      "buckets": [
        {"key": "payment-service", "doc_count": 234},
        {"key": "user-service", "doc_count": 156}
      ]
    },
    "error_levels": {
      "buckets": [
        {"key": "ERROR", "doc_count": 390},
        {"key": "WARN", "doc_count": 450}
      ]
    }
  },
  "hits_count": 0
}
```

---

## Elasticsearch Use Cases

### 1. Log Analysis
```bash
# Find all errors in the last hour
curl -X POST http://localhost:8001/api/v1/elasticsearch/search \
  -H "Content-Type: application/json" \
  -d '{
    "index": "logs-*",
    "query": {
      "bool": {
        "must": [
          {"term": {"level": "ERROR"}},
          {"range": {"@timestamp": {"gte": "now-1h"}}}
        ]
      }
    },
    "sort": ["@timestamp:desc"]
  }'
```

### 2. Error Investigation
```bash
# Count errors by service
curl -X POST http://localhost:8001/api/v1/elasticsearch/aggregate \
  -H "Content-Type: application/json" \
  -d '{
    "index": "application-errors",
    "aggregations": {
      "errors_by_service": {
        "terms": {"field": "service.keyword", "size": 20}
      }
    },
    "size": 0
  }'
```

### 3. Pattern Detection
```bash
# Find recurring error patterns
curl -X POST http://localhost:8001/api/v1/elasticsearch/search \
  -H "Content-Type: application/json" \
  -d '{
    "index": "logs-*",
    "query": {
      "match_phrase": {"message": "connection timeout"}
    },
    "aggregations": {
      "affected_services": {
        "terms": {"field": "service.keyword"}
      }
    },
    "size": 10
  }'
```

---

## Elasticsearch Configuration

### Environment Variables (.env)
```bash
# Elasticsearch Configuration
ELASTICSEARCH_ENABLED=true
ELASTICSEARCH_HOST=172.20.90.117
ELASTICSEARCH_PORT=9200
ELASTICSEARCH_SCHEME=http
ELASTICSEARCH_USER=bbguser
ELASTICSEARCH_PASSWORD=your-secure-password
ELASTICSEARCH_VERIFY_CERTS=false
ELASTICSEARCH_MAX_RETRIES=3
ELASTICSEARCH_TIMEOUT=30
```

### Security Notes
- Credentials stored in environment variables only
- Never logged in plain text
- Subprocess curl with authentication per request
- No persistent connections (stateless)
- Configurable timeout per query

---

**Last Updated:** January 21, 2026
**API Version:** v1
**Service Version:** 1.0.0
**Phase:** 2 (Elasticsearch Integration)
