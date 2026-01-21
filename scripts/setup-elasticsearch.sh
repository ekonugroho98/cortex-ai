#!/bin/bash
# Setup script for Elasticsearch credentials

echo "=== Elasticsearch Setup Script ==="
echo ""
echo "Please provide Elasticsearch credentials:"
echo ""

read -p "Elasticsearch Host [172.20.90.117]: " ES_HOST
ES_HOST=${ES_HOST:-172.20.90.117}

read -p "Elasticsearch Port [9200]: " ES_PORT
ES_PORT=${ES_PORT:-9200}

read -p "Elasticsearch Username [bbguser]: " ES_USER
ES_USER=${ES_USER:-bbguser}

read -sp "Elasticsearch Password: " ES_PASSWORD
echo ""
echo ""

read -p "Test connection now? [y/N]: " TEST_CONN
TEST_CONN=${TEST_CONN:-n}

if [ "$TEST_CONN" = "y" ] || [ "$TEST_CONN" = "Y" ]; then
    echo ""
    echo "Testing connection..."
    response=$(curl -s http://${ES_HOST}:${ES_PORT} -u ${ES_USER}:${ES_PASSWORD})

    if echo "$response" | grep -q "cluster_name"; then
        echo "✓ Connection successful!"
        echo "$response" | python3 -m json.tool
    else
        echo "✗ Connection failed!"
        echo "$response"
        exit 1
    fi
fi

echo ""
echo "Adding to .env file..."
echo ""

# Check if ELASTICSEARCH_ variables already exist
if grep -q "^ELASTICSEARCH_" .env; then
    echo "Updating existing Elasticsearch configuration..."
    sed -i '' "s/^ELASTICSEARCH_ENABLED=.*/ELASTICSEARCH_ENABLED=true/" .env
    sed -i '' "s/^ELASTICSEARCH_HOST=.*/ELASTICSEARCH_HOST=${ES_HOST}/" .env
    sed -i '' "s/^ELASTICSEARCH_PORT=.*/ELASTICSEARCH_PORT=${ES_PORT}/" .env
    sed -i '' "s/^ELASTICSEARCH_USER=.*/ELASTICSEARCH_USER=${ES_USER}/" .env
    sed -i '' "s/^ELASTICSEARCH_PASSWORD=.*/ELASTICSEARCH_PASSWORD=${ES_PASSWORD}/" .env
else
    echo "Adding new Elasticsearch configuration..."
    cat >> .env << EOF

# Elasticsearch Configuration (Phase 2)
ELASTICSEARCH_ENABLED=true
ELASTICSEARCH_HOST=${ES_HOST}
ELASTICSEARCH_PORT=${ES_PORT}
ELASTICSEARCH_SCHEME=http
ELASTICSEARCH_USER=${ES_USER}
ELASTICSEARCH_PASSWORD=${ES_PASSWORD}
ELASTICSEARCH_VERIFY_CERTS=false
ELASTICSEARCH_MAX_RETRIES=3
ELASTICSEARCH_TIMEOUT=30
EOF
fi

echo ""
echo "✓ Elasticsearch configuration added to .env"
echo ""
echo "Next steps:"
echo "1. Restart the server: make dev"
echo "2. Test health check: curl http://localhost:8001/api/v1/elasticsearch/health"
