"""Assertions run against the mocked AWS account after `terraform apply` (see local-test.sh)."""
import json
import os

import boto3

EP = os.environ.get("AWS_ENDPOINT_URL")  # unset = real AWS
OUT = {k: v["value"] for k, v in json.load(open(os.environ["TF_OUTPUTS"])).items()}
ec2 = boto3.client("ec2", endpoint_url=EP)
s3 = boto3.client("s3", endpoint_url=EP)
iam = boto3.client("iam", endpoint_url=EP)
PASSED = []


def check(name, cond, detail=""):
    if not cond:
        raise SystemExit(f"FAIL: {name} {detail}")
    PASSED.append(name)
    print(f"PASS: {name}" + (f" ({detail})" if detail else ""))

ddb = boto3.client("dynamodb", endpoint_url=EP)
from load_data import load_all
counts = load_all()
check("batch-write loaded all 4 tables", counts == {"ContentCatalog": 5, "Forum": 2, "Post": 3, "Comment": 3}, str(counts))
for t, n in counts.items():
    check(f"{t} scan returns {n} items", ddb.scan(TableName=t, Select="COUNT")["Count"] == n)
# Edit an item (the guide edits attributes in the console) and read it back
ddb.update_item(TableName="ContentCatalog", Key={"Id": {"N": "202"}}, UpdateExpression="SET Published = :p, Difficulty = :d",
                ExpressionAttributeValues={":p": {"BOOL": True}, ":d": {"S": "Easy peasy"}})
it = ddb.get_item(TableName="ContentCatalog", Key={"Id": {"N": "202"}})["Item"]
check("item edit persisted (flexible schema: new attribute added)", it["Published"]["BOOL"] and it["Difficulty"]["S"] == "Easy peasy")

import botocore
from queries import *
p = get_project(3)
check("GetItem with projection returns only requested attributes", set(p) == {"Title", "ContentType", "Services"}, str(sorted(p)))
c = comments_on_post("AWS", "How do I query DynamoDB?")
check("Query by partition key returns the 2 comments in sort order", [x["CommentDateTime"]["S"] for x in c] == sorted(x["CommentDateTime"]["S"] for x in c) and len(c) == 2)
u = comments_by_user_since("User B", "2026-11-21T00:00:00Z")
check("GSI query with sort-key condition", len(u) == 1 and u[0]["Comment"]["S"] == "And security groups.")
v = posts_in_forum_with_min_views("AWS", 100)
check("Query + FilterExpression (Views >= 100)", [x["Subject"]["S"] for x in v] == ["How do I query DynamoDB?"])
before = int(ddb.get_item(TableName="Forum", Key={"Name": {"S": "Events"}})["Item"]["Messages"]["N"])
add_comment_transaction("Events", "Build & Brew meetup", "User A", "I'll be there!")
after = int(ddb.get_item(TableName="Forum", Key={"Name": {"S": "Events"}})["Item"]["Messages"]["N"])
check("transaction wrote comment AND incremented Forum.Messages", after == before + 1 and len(comments_on_post("Events", "Build & Brew meetup")) == 1)
try:
    add_comment_transaction("NoSuchForum", "x", "User A", "should roll back")
    rolled = False
except botocore.exceptions.ClientError as e:
    rolled = e.response["Error"]["Code"] == "TransactionCanceledException"
check("failed condition cancels the WHOLE transaction (no orphan comment)", rolled and not comments_on_post("NoSuchForum", "x"))

print(f"ALL {len(PASSED)} CHECKS PASSED")
