#!/bin/bash
set -e
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
exec docker compose --env-file ../.env -f ../docker-compose.yml -f ./docker-compose.yml "$@"
