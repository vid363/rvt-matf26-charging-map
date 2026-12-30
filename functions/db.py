import os

import boto3

# One object per table for every Lambda. Created once per Lambda instance, then reused by every call.
# The table names come from provider.environment in serverless.yml.
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])
towns_table = dynamodb.Table(os.environ["TOWNS_TABLE_NAME"])
