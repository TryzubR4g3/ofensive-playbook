#!/bin/bash
# Run only on an ephemeral Linux runner. No production endpoints or secrets.
set -euo pipefail
cd "$(dirname "$0")"
export LAB_DIR LAB_PASSWORD LAB_KEY KIBANA_PASSWORD COMPOSE_PROJECT_NAME
LAB_DIR=$(mktemp -d)
LAB_PASSWORD=$(openssl rand -hex 24)
LAB_KEY=$(openssl rand -hex 24)
KIBANA_PASSWORD=$(openssl rand -hex 24)
COMPOSE_PROJECT_NAME=bb-test-$(openssl rand -hex 8)

cleanup() {
  if [ "$?" -ne 0 ]; then
    docker compose logs --tail=20 es logstash kibana
  fi
  docker compose down --volumes
}
trap cleanup EXIT

openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=es' \
  -addext 'subjectAltName=DNS:es' -keyout "$LAB_DIR/server.key" \
  -out "$LAB_DIR/server.crt" 2>/dev/null
# Elasticsearch reads the bind mount as UID 1000 in the root group.
sudo chgrp 0 "$LAB_DIR/server.key"
chmod 640 "$LAB_DIR/server.key"
docker compose pull --quiet
docker compose up -d es
docker compose run --rm verifier bootstrap
docker compose up -d kibana logstash
docker compose run --rm verifier verify
