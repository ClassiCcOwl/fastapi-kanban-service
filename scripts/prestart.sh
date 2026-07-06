#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Starting pre-start script...${NC}"
echo -e "${GREEN}========================================${NC}"

# Wait for database to be ready
echo -e "${YELLOW}Waiting for database to be ready...${NC}"
MAX_RETRIES=30
RETRY_COUNT=0

until uv run alembic current > /dev/null 2>&1; do
    RETRY_COUNT=$((RETRY_COUNT + 1))
    if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
        echo -e "${RED}Database not ready after $MAX_RETRIES attempts. Exiting.${NC}"
        exit 1
    fi
    echo -e "${YELLOW}Waiting for database... (attempt $RETRY_COUNT/$MAX_RETRIES)${NC}"
    sleep 2
done

echo -e "${GREEN}Database is ready!${NC}"

# Run migrations
echo -e "${YELLOW}Running database migrations...${NC}"
uv run alembic upgrade head

if [ $? -eq 0 ]; then
    echo -e "${GREEN}Migrations completed successfully!${NC}"
else
    echo -e "${RED}Migrations failed!${NC}"
    exit 1
fi

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Pre-start script completed!${NC}"
echo -e "${GREEN}========================================${NC}"