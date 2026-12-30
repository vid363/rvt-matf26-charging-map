import unicodedata

CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "dj", "е": "e", "ж": "z",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "c", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "c", "џ": "dz", "ш": "s", "đ": "dj",
}

# Words OCM adds around a town name: "Novi Sad Municipality", "Градска општина Гроцка".
NOISE_WORDS = ("urban", "municipality", "gradska", "opstina")

TOWN_ALIASES = {"belgrade": "beograd", "belgrad": "beograd"}

# Serbian postal codes 11000-11999 belong to the City of Belgrade.
BELGRADE_POSTCODE_PREFIX = "11"


def normalize_town(text) -> str:
    """'  Београд ', 'Belgrade', 'BEOGRAD' -> 'beograd'. Used both when writing and when searching."""
    text = text.strip().lower()
    text = text.translate(str.maketrans(CYRILLIC_TO_LATIN))
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if unicodedata.combining(c) == 0)
    text = " ".join([word for word in text.split() if word not in NOISE_WORDS])
    text = TOWN_ALIASES.get(text, text)
    return text


def town_from_address(address):
    """The town we store for a charger: OCM's town text, normalized."""
    town = address.get("Town")
    if town is None and (address.get("Postcode") or "").startswith(BELGRADE_POSTCODE_PREFIX):
        town = "Belgrade"

    return normalize_town(town) if town is not None else ""
