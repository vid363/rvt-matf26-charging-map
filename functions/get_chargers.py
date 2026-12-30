from boto3.dynamodb.conditions import Key, Attr, And
from functools import reduce

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    #TODO Optimize query, accept geohashing

    params = event.get("queryStringParameters") or {}

    # Serbia doesn't have many chargers (at the time of this project, 128),
    # so scanning the table and returning all is acceptable in this case.
    # For expanding beyond Serbia, probably better to return nearest chargers
    #  according to the current view of the map

    town = params.get("town") or ""
    verified = params.get("verified") or ""
    min_points = params.get("minPoints") or "0"

    if not min_points.isdecimal():
        return json_response(400, {"message": "Broj priključaka mora biti ceo broj!"})

    conditions = []
    if verified == "true":
        conditions.append(Attr('isRecentlyVerified').eq(True))
    if int(min_points) > 0:
        conditions.append(Attr('numberOfPoints').gte(int(min_points)))

    options = {}
    if conditions:
        options["FilterExpression"] = reduce(And, conditions)

    if town:
        result = table.query(
            IndexName='TownIndex',
            KeyConditionExpression=Key('town').eq(normalize_town(town)),
            **options
        )
    else:
        result = table.scan(**options)

    return json_response(200, {"count": len(result["Items"]), "chargers": result["Items"]})