#!/usr/bin/env bash
# Real-AWS evidence: the guide's own CloudShell/CLI commands, then a few reads back.
set -eu
./cli-commands.sh
echo "--- item counts per table"
for t in ContentCatalog Forum Post Comment; do echo "$t: $(aws dynamodb scan --table-name $t --select COUNT --query Count --output text) items"; done
echo "--- query: all comments on one post (partition-key query)"
aws dynamodb query --table-name Comment --key-condition-expression 'Id = :id' --expression-attribute-values '{":id":{"S":"AWS#How do I query DynamoDB?"}}' --query 'Items[].[CommentDateTime.S,Comment.S,PostedBy.S]' --output text 2>&1 | head -5
