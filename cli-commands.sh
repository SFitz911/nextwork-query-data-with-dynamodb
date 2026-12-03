#!/usr/bin/env bash
# The CloudShell / AWS CLI commands from the guide (real AWS). Executed for real by real-extra.sh.
set -euo pipefail
for t in ContentCatalog Forum Post Comment; do
  aws dynamodb batch-write-item --request-items file://data/$t.json
done
aws dynamodb get-item --table-name ContentCatalog --key '{"Id":{"N":"1"}}'
