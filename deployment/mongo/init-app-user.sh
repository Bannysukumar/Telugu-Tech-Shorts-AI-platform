#!/bin/bash
set -euo pipefail

mongosh --quiet <<EOF
db = db.getSiblingDB("${MONGO_DATABASE}");
db.createUser({
  user: "${MONGO_APP_USERNAME}",
  pwd: "${MONGO_APP_PASSWORD}",
  roles: [
    { role: "readWrite", db: "${MONGO_DATABASE}" },
    { role: "dbAdmin", db: "${MONGO_DATABASE}" }
  ]
});
EOF
