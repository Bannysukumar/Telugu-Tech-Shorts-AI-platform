#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="$ROOT_DIR/storage/backups/$STAMP"
mkdir -p "$DEST"

cd "$ROOT_DIR"
docker compose exec -T mongodb mongodump \
  --username "$MONGO_ROOT_USERNAME" \
  --password "$MONGO_ROOT_PASSWORD" \
  --authenticationDatabase admin \
  --db "${MONGO_DATABASE:-telugu_tech_shorts}" \
  --archive > "$DEST/mongo.archive"

tar -czf "$DEST/storage-metadata.tgz" -C "$ROOT_DIR/storage" videos thumbnails audio scripts subtitles || true
echo "Backup written to $DEST"
