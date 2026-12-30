from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    #TODO Optimize query, accept geohashing

    town = (event.get("queryStringParameters") or {}).get("town")

    # Serbia doesn't have many chargers (at the time of this project, 128),
    # so scanning the table and returning all is acceptable in this case.
    # For expanding beyond Serbia, probably better to return nearest chargers
    #  according to the current view of the map
    if town:
        result = table.query(
            IndexName='TownIndex',
            KeyConditionExpression=Key('town').eq(normalize_town(town))
        )
    else:
        result = table.scan()

    return json_response(200, {"count": len(result["Items"]), "chargers": result["Items"]})