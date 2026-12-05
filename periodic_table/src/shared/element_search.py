from dataclasses import dataclass


_EXTRA_KEYS = ("appearance", "discovered_by", "named_by")
_FIELD_KEYS = {"group", "period", "block", "category", "phase", "symbol", "name"}


@dataclass(frozen=True, slots=True)
class SearchEntry:
    number: str
    symbol: str
    name: str
    category: str
    phase: str
    block: str
    group: str
    period: str
    extras: tuple[str, ...]


def build_entry(element) -> SearchEntry:
    extras = tuple(
        str(element.properties[key]).casefold()
        for key in _EXTRA_KEYS
        if element.properties.get(key)
    )
    return SearchEntry(
        number=str(element.number),
        symbol=element.symbol.casefold(),
        name=element.name.casefold(),
        category=element.category.casefold(),
        phase=element.phase.casefold(),
        block=(element.block or "").casefold(),
        group=str(element.group or ""),
        period=str(element.period),
        extras=extras,
    )


def score(query: str, entry: SearchEntry) -> int:
    """Return a relevance score; zero means no match.

    The query is expected to be casefolded and stripped of surrounding
    whitespace by the caller.
    """
    if ":" in query:
        key, _, value = query.partition(":")
        key, value = key.strip(), value.strip()
        if key in _FIELD_KEYS and value:
            return 100 if getattr(entry, key) == value else 0
    if query.isdigit():
        return 100 if query == entry.number else 0
    if query == entry.symbol:
        return 100
    if query == entry.name:
        return 95
    if entry.name.startswith(query):
        return 80
    if len(query) <= 2:
        return 70 if entry.symbol.startswith(query) else 0
    if query in entry.name:
        return 50
    if query == entry.phase or f" {query}" in f" {entry.category}":
        return 40
    if query != "metal" and any(query in extra for extra in entry.extras):
        return 20
    return 0
