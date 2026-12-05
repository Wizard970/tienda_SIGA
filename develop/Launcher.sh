#!/usr/bin/env bash
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
docker compose --env-file "$DIR/../.env" -f "$DIR/docker-compose.yml" down
docker compose --env-file "$DIR/../.env" -f "$DIR/docker-compose.yml" up --build