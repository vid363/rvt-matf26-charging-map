import json
import logging
import urllib.parse
import urllib.request

from decimal import Decimal
from math import asin, cos, radians, sin, sqrt

from functions.db import towns_table
from functions.towns import normalize_town

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

# Every city and town in Serbia, from OpenStreetMap.
OVERPASS_QUERY = """
[out:json][timeout:10];
area["ISO3166-1"="RS"][admin_level=2]->.serbia;
node(area.serbia)[place~"^(city|town)$"];
out;
"""

EARTH_RADIUS_KM = 6371

# A charger further than this from every town stays without one, instead of getting a misleading one.
MAX_DISTANCE_KM = 25


def fetch_towns():
    """Downloads the towns from OpenStreetMap, as items for the towns table."""
    request = urllib.request.Request(
        OVERPASS_URL,
        data=urllib.parse.urlencode({"data": OVERPASS_QUERY}).encode(),
        headers={"User-Agent": "ev-chargers-matf/1.0"},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        elements = json.load(response)["elements"]

    # A dict keeps one item per town: DynamoDB rejects a batch that has the same key twice.
    towns = {}
    for element in elements:
        tags = element["tags"]
        name = tags.get("name:sr-Latn") or tags.get("name")
        town = normalize_town(name or "")
        if town:
            towns[town] = {
                "town": town,
                "name": name,
                "latitude": Decimal(str(element["lat"])),
                "longitude": Decimal(str(element["lon"])),
            }
    return list(towns.values())


def load_towns():
    """The saved towns. Towns don't move, so they are downloaded only when the table is empty."""
    towns = towns_table.scan()["Items"]
    if towns:
        return towns

    try:
        towns = fetch_towns()
    except Exception as err:
        # The chargers matter more: without the towns, the sync still saves them.
        logging.error(f"Towns could not be downloaded: {err}")
        return []

    with towns_table.batch_writer() as batch:
        for town in towns:
            batch.put_item(Item=town)
    return towns


def distance_km(lat1, lon1, lat2, lon2):
    """The distance between two points on Earth (haversine formula)."""
    lat1, lon1, lat2, lon2 = (radians(float(value)) for value in (lat1, lon1, lat2, lon2))
    a = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * asin(sqrt(a))


def nearest_town(latitude, longitude, towns):
    """The closest of the towns, or None when there is none within MAX_DISTANCE_KM."""

    def distance(town):
        return distance_km(latitude, longitude, town["latitude"], town["longitude"])

    closest = min(towns, key=distance, default=None)
    if closest is None or distance(closest) > MAX_DISTANCE_KM:
        return None
    return closest
