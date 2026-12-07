from dataclasses import replace

import pytest

import domain.elements as element_data


def test_element_catalog_contains_118_unique_and_well_formed_records():
    elements = element_data.ELEMENTS_BY_NUMBER

    assert len(elements) == 118
    assert len({item.symbol for item in elements.values()}) == 118
    assert len({item.name.casefold() for item in elements.values()}) == 118
    assert set(elements) == set(range(1, 119))


def test_element_integrity_rejects_duplicate_symbols():
    elements = dict(element_data.ELEMENTS_BY_NUMBER)
    elements[2] = replace(elements[2], symbol=elements[1].symbol)

    with pytest.raises(ValueError, match="Duplicate element symbol"):
        element_data._validate_elements(elements)


def test_element_integrity_rejects_invalid_period():
    elements = dict(element_data.ELEMENTS_BY_NUMBER)
    elements[1] = replace(elements[1], period=8)

    with pytest.raises(ValueError, match="invalid period"):
        element_data._validate_elements(elements)


def test_corrupt_element_properties_json_is_not_silently_ignored(monkeypatch):
    def corrupt_read(_path, encoding=None):
        return "{ invalid json"

    monkeypatch.setattr(element_data.Path, "read_text", corrupt_read)

    with pytest.raises(RuntimeError, match="Unable to load element properties"):
        element_data._load_element_properties()
