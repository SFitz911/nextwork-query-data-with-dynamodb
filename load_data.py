#!/usr/bin/env python3
"""Load the sample JSON files into DynamoDB, the boto3 equivalent of the guide's
`aws dynamodb batch-write-item --request-items file://<Table>.json` CloudShell commands."""
import glob
import json
import os

import boto3

ddb = boto3.client("dynamodb", endpoint_url=os.environ.get("AWS_ENDPOINT_URL"))


def load_all(folder="data"):
    counts = {}
    for f in sorted(glob.glob(os.path.join(folder, "*.json"))):
        req = json.load(open(f))
        resp = ddb.batch_write_item(RequestItems=req)
        assert not resp.get("UnprocessedItems"), resp["UnprocessedItems"]
        for t, items in req.items():
            counts[t] = len(items)
    return counts


if __name__ == "__main__":
    print(load_all())
