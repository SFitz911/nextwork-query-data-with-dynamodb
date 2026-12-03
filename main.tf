# The four NextWork tables from the guide (on-demand billing = free-tier friendly, no capacity planning)
resource "aws_dynamodb_table" "content_catalog" {
  name         = "ContentCatalog"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "Id"
  attribute {
    name = "Id"
    type = "N"
  }
}

resource "aws_dynamodb_table" "forum" {
  name         = "Forum"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "Name"
  attribute {
    name = "Name"
    type = "S"
  }
}

resource "aws_dynamodb_table" "post" {
  name         = "Post"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "ForumName"
  range_key    = "Subject"
  attribute {
    name = "ForumName"
    type = "S"
  }
  attribute {
    name = "Subject"
    type = "S"
  }
}

resource "aws_dynamodb_table" "comment" {
  name         = "Comment"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "Id"
  range_key    = "CommentDateTime"
  attribute {
    name = "Id"
    type = "S"
  }
  attribute {
    name = "CommentDateTime"
    type = "S"
  }
  attribute {
    name = "PostedBy"
    type = "S"
  }
  global_secondary_index {          # lets us query "all comments by a user"
    name            = "PostedBy-index"
    hash_key        = "PostedBy"
    range_key       = "CommentDateTime"
    projection_type = "ALL"
  }
}

output "tables" { value = [aws_dynamodb_table.content_catalog.name, aws_dynamodb_table.forum.name, aws_dynamodb_table.post.name, aws_dynamodb_table.comment.name] }
