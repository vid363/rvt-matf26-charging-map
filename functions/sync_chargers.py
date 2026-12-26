import json
import os
import urllib.parse
import urllib.request
import logging

from decimal import Decimal

from functions.db import table
from functions.towns import town_from_address

OCM_URL = "https://api.openchargemap.io/v3/poi"
OCM_API_KEY = os.environ["OCM_API_KEY"]


def fetch_chargers():
    """Downloads every charger in Serbia from Open Charge Map, as a list of dicts."""
    # TODO: the same URL you called with curl: key, countrycode, maxresults, compact, verbose.
    #       The key comes from os.environ["OCM_API_KEY"], never write it into the code.
    headers = { 
        "X-API-KEY": OCM_API_KEY,
        "User-Agent": "ev-chargers-matf/1.0",
    }

    query_params = {
        "countrycode": "RS",
        "maxresults": 100,
    }

    request = urllib.request.Request(f"{OCM_URL}?{urllib.parse.urlencode(query_params)}", headers=headers)

    try:
        with urllib.request.urlopen(request) as response:
            logging.info(response)
            return json.load(response)
    except Exception as err:
        raise err

    # TODO: download it with urllib.request and return json.load(response)


def to_item(charger):
    """One OCM charger (see docs/ocm-primer.json) -> one item for our DynamoDB table."""
    # TODO: keep only what the page needs ("Prikaz na mapi" in projekat.pdf):
    #       chargerId (the primary key, a string), town (town_from_address, for searching), townRaw (as OCM wrote it),
    #       title, addressLine1, postcode, latitude, longitude, numberOfPoints, isRecentlyVerified
    # Hint: boto3 refuses Python floats; DynamoDB numbers must be Decimal(str(value)).
    # Hint: DynamoDB refuses an empty string as an index key.
    address = charger["AddressInfo"]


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
    # TODO: fetch the chargers, turn each one into an item and write them all into the table.
    #       table.batch_writer() writes many items at once.
    # TODO: return something short to look at in the logs, for example how many chargers were written

    try:
        data = fetch_chargers()
        with table.batch_writer() as batch:
            for charger in data:
                batch.put_item(Item=to_item(charger))
    except urllib.error.HTTPError as err:
        logging.error(f"{err.url} | status_code {err.code} | reason: {err.reason}")
        raise err
    except Exception as err:
        logging.error(f"The following exception occurred: {str(err)}")
        raise err

    return {"status": "SUCCESS", "numberOfChargers": len(data)}    
