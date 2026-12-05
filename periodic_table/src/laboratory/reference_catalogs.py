"""Safe, reference-only JSON catalogs for the Chart page.

Imported entries are descriptive records. They are deliberately not converted
into ChemicalReaction instances and are never registered with the simulator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import tempfile

_MAX_CATALOG_BYTES = 256_000
_ALLOWED_ENTRY_KEYS = {"id", "name", "equation", "description", "source", "tags"}


@dataclass
class ReferenceCatalog:
    slug: str
    name: str
    enabled: bool = True
    entries: list[dict[str, object]] = field(default_factory=list)


def catalogs_dir() -> Path:
    directory = Path.home() / ".periodic_table" / "reference_catalogs"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.casefold()).strip("-")
    return re.sub(r"-+", "-", slug) or "catalog"


def _validate_payload(data: object) -> tuple[str, bool, list[dict[str, object]]]:
    if not isinstance(data, dict):
        raise ValueError("Catalog must be a JSON object.")
    unknown_top_level = set(data) - {"schema_version", "name", "enabled", "entries"}
    if unknown_top_level:
        raise ValueError(
            "Catalog has unsupported fields: "
            + ", ".join(sorted(unknown_top_level))
            + "."
        )
    if data.get("schema_version", 1) != 1:
        raise ValueError("Only catalog schema version 1 is supported.")
    name = data.get("name")
    enabled = data.get("enabled", True)
    entries = data.get("entries")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Catalog name must be non-empty text.")
    if type(enabled) is not bool:
        raise ValueError("Catalog enabled must be a boolean.")
    if not isinstance(entries, list):
        raise ValueError("Catalog entries must be a list.")
    validated: list[dict[str, object]] = []
    for number, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ValueError(f"Entry {number} must be a JSON object.")
        unknown = set(entry) - _ALLOWED_ENTRY_KEYS
        if unknown:
            raise ValueError(
                f"Entry {number} has unsupported fields: {', '.join(sorted(unknown))}."
            )
        entry_name = entry.get("name")
        if not isinstance(entry_name, str) or not entry_name.strip():
            raise ValueError(f"Entry {number} requires a non-empty name.")
        for key in ("id", "equation", "description", "source"):
            value = entry.get(key, "")
            if not isinstance(value, str):
                raise ValueError(f"Entry {number} field {key!r} must be text.")
        tags = entry.get("tags", [])
        if not isinstance(tags, list) or any(
            not isinstance(tag, str) or not tag.strip() for tag in tags
        ):
            raise ValueError(f"Entry {number} tags must be non-empty text values.")
        validated.append({
            "id": entry.get("id") or f"entry-{number}",
            "name": entry_name.strip(),
            "equation": entry.get("equation", ""),
            "description": entry.get("description", ""),
            "source": entry.get("source", ""),
            "tags": tags,
        })
    return name.strip(), enabled, validated


def _path_for(slug: str) -> Path:
    if not isinstance(slug, str) or slugify(slug) != slug:
        raise ValueError("Invalid catalog identifier.")
    return catalogs_dir() / f"{slug}.json"


def save_catalog(catalog: ReferenceCatalog) -> Path:
    payload = {
        "schema_version": 1,
        "name": catalog.name,
        "enabled": catalog.enabled,
        "entries": catalog.entries,
    }
    name, enabled, entries = _validate_payload(payload)
    path = _path_for(catalog.slug)
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json.dumps(
        {
            "schema_version": 1,
            "name": name,
            "enabled": enabled,
            "entries": entries,
        },
        ensure_ascii=False,
        indent=2,
    ) + "\n"
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.stem}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
            temporary = Path(stream.name)
        os.replace(temporary, path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()
    return path


def load_catalogs() -> list[ReferenceCatalog]:
    try:
        paths = sorted(catalogs_dir().glob("*.json"))
    except OSError:
        return []
    loaded: list[ReferenceCatalog] = []
    for path in paths:
        try:
            if path.stat().st_size > _MAX_CATALOG_BYTES:
                continue
            data = json.loads(path.read_text(encoding="utf-8"))
            name, enabled, entries = _validate_payload(data)
            loaded.append(ReferenceCatalog(path.stem, name, enabled, entries))
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            continue
    return loaded


def import_catalog_data(data: object) -> ReferenceCatalog:
    try:
        encoded_size = len(
            json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        )
    except (TypeError, ValueError) as error:
        raise ValueError(f"Catalog is not valid JSON data: {error}") from error
    if encoded_size > _MAX_CATALOG_BYTES:
        raise ValueError("Catalog exceeds the 256,000-byte size limit.")
    name, enabled, entries = _validate_payload(data)
    directory = catalogs_dir()
    base = slugify(name)
    slug = base
    suffix = 2
    while (directory / f"{slug}.json").exists():
        slug = f"{base}-{suffix}"
        suffix += 1
    catalog = ReferenceCatalog(slug, name, enabled, entries)
    save_catalog(catalog)
    return catalog


def import_catalog(path: str | Path) -> ReferenceCatalog:
    source = Path(path)
    try:
        if source.stat().st_size > _MAX_CATALOG_BYTES:
            raise ValueError("Catalog file exceeds the 256,000-byte limit.")
        data = json.loads(source.read_text(encoding="utf-8"))
    except ValueError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Could not read catalog JSON: {error}") from error
    return import_catalog_data(data)


def export_catalog_data(slug: str) -> str:
    path = _path_for(slug)
    if path.stat().st_size > _MAX_CATALOG_BYTES:
        raise ValueError("Saved catalog exceeds the export size limit.")
    data = json.loads(path.read_text(encoding="utf-8"))
    _validate_payload(data)
    return json.dumps(data, ensure_ascii=False, indent=2)


def delete_catalog(slug: str) -> None:
    try:
        _path_for(slug).unlink()
    except FileNotFoundError:
        pass
