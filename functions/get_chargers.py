from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    #TODO Optimize query, accept geohashing

    town = event["queryStringParameters"].get("town")

    if town is None:
        return json_response(400, {"message": "No town provided"})

    town = normalize_town(town)

    result = table.query(
        IndexName='TownIndex',
        KeyConditionExpression=Key('town').eq(town)
    )

    return json_response(200, {"count": len(result["Items"]), "chargers": result["Items"]})
