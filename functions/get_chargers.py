from boto3.dynamodb.conditions import Key

from functions.db import table
from functions.responses import json_response
from functions.towns import normalize_town


def handler(event, context):
    # TODO: read ?town=... from event["queryStringParameters"] (it is None when there are no parameters)
    #       and normalize it exactly the way sync_chargers did when writing.
    # TODO: Query the table's GSI for that town. Not a Scan: it would read the whole table.
    # TODO: return json_response(200, {...}) with the chargers and how many there are

    town = event["queryStringParameters"].get("town")

    if town is None:
        return json_response(400, {"message": "No town provided"})

    town = normalize_town(town)

    result = table.query(
        IndexName='TownIndex',
        KeyConditionExpression=Key('town').eq(town)
    )

    return json_response(200, {"data": result})
