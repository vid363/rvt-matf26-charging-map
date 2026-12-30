import json
import os
import urllib.parse
import urllib.request
import logging

from decimal import Decimal

from functions.db import table
from functions.towns import town_from_address
from functions.responses import json_response

OCM_URL = "https://api.openchargemap.io/v3/poi"
OCM_API_KEY = os.environ["OCM_API_KEY"]


def fetch_chargers():
    """Downloads every charger in Serbia from Open Charge Map, as a list of dicts."""
    #TODO Look into query params for api call to optimize

    headers = { 
        "X-API-KEY": OCM_API_KEY,
        "User-Agent": "ev-chargers-matf/1.0",
    }

    query_params = {
        "countrycode": "RS",
        "maxresults": 1000,
    }

    request = urllib.request.Request(f"{OCM_URL}?{urllib.parse.urlencode(query_params)}", headers=headers)

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except Exception as err:
        raise err


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""
    address = charger["AddressInfo"]

    #TODO Add geohash for faster lookup
    item = {
        "chargerId": str(charger["ID"]),
        "town": town_from_address(address),
        "townRaw": address.get("Town"),
        "title": address.get("Title"),
        "addressLine1": address.get("AddressLine1"),
        "postcode": address.get("Postcode"),
        "latitude": Decimal(str(address["Latitude"])),
        "longitude": Decimal(str(address["Longitude"])),
        "numberOfPoints": charger.get("NumberOfPoints"),
        "isRecentlyVerified": charger.get("IsRecentlyVerified")
    }

    return {key: value for key, value in item.items() if value not in (None, "")}


def handler(event, context):
    try:
        data = fetch_chargers()
        with table.batch_writer() as batch:
            for charger in data:
                batch.put_item(Item=to_item(charger))
    except urllib.error.HTTPError as err:
        logging.error(f"{err.url} | status_code {err.code} | reason: {err.reason}")
        if "requestContext" not in event:
            raise err
        return json_response(500, {"message": "OCM trenutno nije dostupan"})
    except Exception as err:
        logging.error(f"The following exception occurred: {str(err)}")
        if "requestContext" not in event:
            raise err
        return json_response(500, {"message": "Neocekivana greska"})

    # return {"status": "SUCCESS", "numberOfChargers": len(data)}
    return json_response(200, {"status": "SUCCESS", "numberOfChargers": len(data)})
