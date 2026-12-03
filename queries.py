#!/usr/bin/env python3
"""The guide's DynamoDB queries and the transaction, as reusable functions."""
import os
from datetime import datetime, timezone

import boto3

ddb = boto3.client("dynamodb", endpoint_url=os.environ.get("AWS_ENDPOINT_URL"))


def get_project(item_id):
    """GetItem with a projection (only fetch what you need), consistent read."""
    return ddb.get_item(TableName="ContentCatalog", Key={"Id": {"N": str(item_id)}},
                        ProjectionExpression="Title, ContentType, Services", ConsistentRead=True).get("Item")


def comments_on_post(forum, subject):
    """Query by partition key: every comment on one post, oldest first."""
    return ddb.query(TableName="Comment", KeyConditionExpression="Id = :id",
                     ExpressionAttributeValues={":id": {"S": f"{forum}#{subject}"}})["Items"]


def comments_by_user_since(user, since_iso):
    """Query a GSI with a sort-key condition: what has a user said since a date?"""
    return ddb.query(TableName="Comment", IndexName="PostedBy-index",
                     KeyConditionExpression="PostedBy = :u AND CommentDateTime >= :t",
                     ExpressionAttributeValues={":u": {"S": user}, ":t": {"S": since_iso}})["Items"]


def posts_in_forum_with_min_views(forum, min_views):
    """Query + filter expression (filter runs AFTER the read; you still pay for what's read)."""
    return ddb.query(TableName="Post", KeyConditionExpression="ForumName = :f", FilterExpression="#v >= :m",
                     ExpressionAttributeNames={"#v": "Views"},
                     ExpressionAttributeValues={":f": {"S": forum}, ":m": {"N": str(min_views)}})["Items"]


def add_comment_transaction(forum, subject, user, text):
    """Transaction: add a comment AND bump the forum's message count. All-or-nothing across two tables."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    ddb.transact_write_items(TransactItems=[
        {"Put": {"TableName": "Comment",
                 "Item": {"Id": {"S": f"{forum}#{subject}"}, "CommentDateTime": {"S": now},
                          "Comment": {"S": text}, "PostedBy": {"S": user}},
                 "ConditionExpression": "attribute_not_exists(Id)"}},
        {"Update": {"TableName": "Forum", "Key": {"Name": {"S": forum}},
                    "UpdateExpression": "ADD Messages :one", "ExpressionAttributeValues": {":one": {"N": "1"}},
                    "ConditionExpression": "attribute_exists(#n)", "ExpressionAttributeNames": {"#n": "Name"}}},
    ])
    return now
