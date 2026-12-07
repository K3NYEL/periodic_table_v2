"""Wikimedia Commons image lookup for integrated reaction products.

Images are resolved lazily and cached in memory for the current app process.
The API is read-only; no reaction or user data is uploaded.
"""

import asyncio
import json
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ReactionProductImage:
    formula: str
    display_name: str
    thumbnail_url: str
    source_url: str
    artist: str
    license_name: str

    @property
    def attribution(self) -> str:
        details = [value for value in (self.artist, self.license_name) if value]
        return " · ".join(details) or "Wikimedia Commons"


# Search terms describe the visible substance, not the reaction procedure.
_PRODUCT_IMAGE_QUERIES = {
    "H₂O": ("Water", "liquid water clear glass"),
    "CO₂": ("Carbon dioxide (dry ice)", "dry ice solid carbon dioxide"),
    "MgO": ("Magnesium oxide", "magnesium oxide white powder"),
    "NaCl": ("Sodium chloride (table salt)", "sodium chloride table salt crystals"),
    "FeS": ("Iron(II) sulfide", "iron sulfide black solid mineral"),
    "NH₃": ("Ammonia", "aqueous ammonia solution laboratory bottle"),
    "Al₂O₃": ("Aluminium oxide", "aluminium oxide white powder alumina"),
    "AlCl₃": ("Aluminium chloride", "aluminium chloride crystals"),
    "CaO": ("Calcium oxide (quicklime)", "calcium oxide quicklime white powder"),
    "CaCl₂": ("Calcium chloride", "calcium chloride white pellets"),
    "CuO": ("Copper(II) oxide", "copper oxide black powder"),
    "KCl": ("Potassium chloride", "potassium chloride crystals"),
    "ZnS": ("Zinc sulfide", "sphalerite zinc sulfide mineral"),
    "AgCl": ("Silver chloride", "silver chloride white precipitate"),
    "Fe₂O₃": ("Iron(III) oxide", "hematite iron oxide mineral"),
}

_IMAGE_CACHE: dict[str, ReactionProductImage | None] = {}
_COMMONS_API = "https://commons.wikimedia.org/w/api.php"


def product_display_name(formula: str) -> str:
    entry = _PRODUCT_IMAGE_QUERIES.get(formula)
    return entry[0] if entry else formula


def _search_commons(formula: str) -> ReactionProductImage | None:
    entry = _PRODUCT_IMAGE_QUERIES.get(formula)
    if entry is None:
        return None

    display_name, search_terms = entry
    params = urlencode(
        {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"{search_terms} filemime:bitmap",
            "gsrnamespace": 6,
            "gsrlimit": 8,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata",
            "iiurlwidth": 800,
            "format": "json",
        }
    )
    request = Request(
        f"{_COMMONS_API}?{params}",
        headers={
            "User-Agent": "PeriodicTableEducationalApp/0.1 (Wikimedia Commons image lookup)"
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, TimeoutError):
        return None

    pages = payload.get("query", {}).get("pages", {})
    for page in pages.values():
        image_info = (page.get("imageinfo") or [{}])[0]
        metadata = image_info.get("extmetadata") or {}
        thumbnail_url = image_info.get("thumburl") or image_info.get("url")
        source_url = image_info.get("descriptionurl")
        if not thumbnail_url or not source_url:
            continue

        artist = metadata.get("Artist", {}).get("value", "")
        license_name = metadata.get("LicenseShortName", {}).get("value", "")
        return ReactionProductImage(
            formula=formula,
            display_name=display_name,
            thumbnail_url=thumbnail_url,
            source_url=source_url,
            artist=_plain_metadata(artist),
            license_name=_plain_metadata(license_name),
        )
    return None


def _plain_metadata(value: str) -> str:
    """Remove simple HTML tags from Commons attribution metadata."""
    import re
    from html import unescape

    return unescape(re.sub(r"<[^>]*>", "", value)).strip()


async def get_reaction_product_image(formula: str) -> ReactionProductImage | None:
    """Return a cached Commons image for a product formula, if available."""
    if formula not in _IMAGE_CACHE:
        _IMAGE_CACHE[formula] = await asyncio.to_thread(_search_commons, formula)
    return _IMAGE_CACHE[formula]


def clear_image_cache() -> None:
    """Clear the in-memory cache; primarily useful for tests."""
    _IMAGE_CACHE.clear()
