#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
BACKUP_DIR="${1:-}"

if [[ -z "$BACKUP_DIR" ]]; then
  BACKUP_DIR="$(ls -1dt "$ROOT_DIR"/storage/backups/* | head -n 1)"
fi

if [[ ! -f "$BACKUP_DIR/mongo.archive" ]]; then
  echo "No mongo.archive found in $BACKUP_DIR"
  exit 1
fi

cd "$ROOT_DIR"
docker compose exec -T mongodb mongorestore \
  --username "$MONGO_ROOT_USERNAME" \
  --password "$MONGO_ROOT_PASSWORD" \
  --authenticationDatabase admin \
  --drop \
  --archive < "$BACKUP_DIR/mongo.archive"

if [[ -f "$BACKUP_DIR/storage-metadata.tgz" ]]; then
  tar -xzf "$BACKUP_DIR/storage-metadata.tgz" -C "$ROOT_DIR/storage"
fi

echo "Restore completed from $BACKUP_DIR"
