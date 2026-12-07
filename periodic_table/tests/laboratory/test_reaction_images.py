import asyncio

import laboratory.reaction_images as reaction_images


def test_product_display_names_cover_integrated_reaction_products():
    assert reaction_images.product_display_name("H₂O") == "Water"
    assert reaction_images.product_display_name("NaCl") == "Sodium chloride (table salt)"
    assert reaction_images.product_display_name("unknown") == "unknown"


def test_commons_lookup_is_cached(monkeypatch):
    reaction_images.clear_image_cache()
    calls = []
    expected = reaction_images.ReactionProductImage(
        formula="H₂O",
        display_name="Water",
        thumbnail_url="https://upload.wikimedia.org/example.jpg",
        source_url="https://commons.wikimedia.org/wiki/File:Water.jpg",
        artist="Example author",
        license_name="CC BY-SA",
    )

    def fake_search(formula):
        calls.append(formula)
        return expected

    monkeypatch.setattr(reaction_images, "_search_commons", fake_search)

    first = asyncio.run(reaction_images.get_reaction_product_image("H₂O"))
    second = asyncio.run(reaction_images.get_reaction_product_image("H₂O"))

    assert first is expected
    assert second is expected
    assert calls == ["H₂O"]
    reaction_images.clear_image_cache()


def test_unknown_product_formula_returns_no_image(monkeypatch):
    reaction_images.clear_image_cache()
    calls = []
    monkeypatch.setattr(
        reaction_images,
        "_search_commons",
        lambda formula: calls.append(formula),
    )

    result = asyncio.run(reaction_images.get_reaction_product_image("Xx₂"))

    assert result is None
    assert calls == ["Xx₂"]
    reaction_images.clear_image_cache()
