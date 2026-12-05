from shared.element_search import SearchEntry, score


def _entry(**overrides):
    values = {
        "number": "26",
        "symbol": "fe",
        "name": "iron",
        "category": "transition metal",
        "phase": "solid",
        "block": "d",
        "group": "8",
        "period": "4",
        "extras": ("silvery metallic", "sir humphry davy"),
    }
    values.update(overrides)
    return SearchEntry(**values)


def test_score_prioritizes_exact_symbol_then_name_and_prefix():
    entry = _entry()
    assert score("fe", entry) == 100
    assert score("iron", entry) == 95
    assert score("ir", entry) == 80
    assert score("ron", entry) == 50


def test_score_supports_explicit_field_queries():
    entry = _entry()
    assert score("group:8", entry) == 100
    assert score("period:4", entry) == 100
    assert score("block:d", entry) == 100
    assert score("phase:solid", entry) == 100
    assert score("category:transition metal", entry) == 100
    assert score("group:9", entry) == 0
    assert score("unknown:8", entry) == 0


def test_score_treats_numeric_queries_as_atomic_numbers_only():
    assert score("26", _entry()) == 100
    assert score("6", _entry()) == 0


def test_score_limits_one_and_two_character_queries_to_symbols():
    assert score("f", _entry()) == 70
    assert score("i", _entry()) == 80
    assert score("fe", _entry()) == 100


def test_score_matches_whole_category_words_without_nonmetal_false_positive():
    assert score("metal", _entry()) == 40
    assert score("metal", _entry(category="nonmetal", extras=())) == 0
    assert score("gas", _entry(category="noble gas", phase="gas")) == 40


def test_score_searches_only_the_preselected_extra_fields():
    assert score("davy", _entry()) == 20
    assert score("wikipedia", _entry(extras=())) == 0
    assert score("https", _entry(extras=())) == 0


def test_score_returns_zero_for_unmatched_queries():
    assert score("xyz", _entry()) == 0
