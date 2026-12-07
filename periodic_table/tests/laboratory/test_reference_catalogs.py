import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import flet as ft
import pytest

from pages.catalog.view import Chart
import pages.catalog.view as catalog_view
from laboratory.reaction_catalog import KNOWN_REACTIONS
from laboratory.reference_catalogs import (
    ReferenceCatalog,
    delete_catalog,
    export_catalog_data,
    import_catalog_data,
    load_catalogs,
    save_catalog,
)


def _sample_payload():
    return {
        "schema_version": 1,
        "name": "Class notes",
        "enabled": True,
        "entries": [
            {
                "id": "water-overview",
                "name": "Water overview",
                "equation": "H₂ + O₂ → H₂O",
                "description": "A reference entry for formula and conservation lessons.",
                "source": "Chemistry class notes",
                "tags": ["introductory", "balanced-equations"],
            }
        ],
    }


def _use_temp_home(monkeypatch, tmp_path):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)


def test_catalog_round_trip_uses_atomic_json_files(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)
    catalog = ReferenceCatalog(
        slug="class-notes",
        name="Class notes",
        entries=_sample_payload()["entries"],
    )

    path = save_catalog(catalog)
    loaded = load_catalogs()

    assert path == tmp_path / ".periodic_table" / "reference_catalogs" / "class-notes.json"
    assert loaded == [catalog]
    assert not list(path.parent.glob("*.tmp"))
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 1


def test_loader_skips_corrupt_oversized_and_incomplete_files(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)
    directory = tmp_path / ".periodic_table" / "reference_catalogs"
    directory.mkdir(parents=True)
    (directory / "broken.json").write_text("{not json", encoding="utf-8")
    (directory / "incomplete.json").write_text(
        json.dumps({"name": "Missing entries"}), encoding="utf-8"
    )
    (directory / "large.json").write_bytes(b" " * 256_001)
    save_catalog(
        ReferenceCatalog(
            slug="valid",
            name="Valid",
            entries=[{"name": "Reference item"}],
        )
    )

    assert [item.slug for item in load_catalogs()] == ["valid"]


def test_import_assigns_unique_slugs_and_export_preserves_data(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)

    first = import_catalog_data(_sample_payload())
    second = import_catalog_data(_sample_payload())

    assert first.slug == "class-notes"
    assert second.slug == "class-notes-2"
    exported = json.loads(export_catalog_data(first.slug))
    assert exported["entries"] == _sample_payload()["entries"]


def test_import_rejects_executable_reaction_recipe_fields(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)
    payload = _sample_payload()
    payload["entries"][0]["reactants"] = [{"formula": "H2"}]

    with pytest.raises(ValueError, match="unsupported fields"):
        import_catalog_data(payload)


def test_delete_removes_only_the_selected_catalog(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)
    first = import_catalog_data(_sample_payload())
    second_payload = _sample_payload()
    second_payload["name"] = "Other notes"
    second = import_catalog_data(second_payload)

    delete_catalog(first.slug)

    assert [item.slug for item in load_catalogs()] == [second.slug]


def test_chart_page_imports_and_displays_reference_only_entries(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)
    chart = Chart()
    chart.update = lambda: None
    chart._import_json.value = json.dumps(_sample_payload())

    chart._import_catalog()

    assert len(chart._catalogs) == 1
    assert chart._catalogs[0].name == "Class notes"
    assert chart._status.value.startswith("Imported Class notes")
    assert any(
        isinstance(control, ft.Container)
        for control in chart._catalog_list.controls
    )
    assert len(chart._catalog_list.controls) == 1


def test_chart_route_uses_catalog_page(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)

    class FakePage:
        def __init__(self):
            self.route = "/chart"
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None
            self.services = []

        def navigate(self, route):
            self.route = route
            self.on_route_change()

        def update(self):
            pass

    from periodic_app import _app

    page = FakePage()
    _app(page)
    main_content = page.views[0].controls[0].controls[1]

    assert isinstance(main_content.content, Chart)
    assert main_content.content._integrated_list.controls



def test_integrated_reactions_render_in_responsive_row_and_search_by_name_or_equation():
    chart = Chart()

    assert isinstance(chart._integrated_list, ft.ResponsiveRow)
    assert len(chart._integrated_list.controls) == len(KNOWN_REACTIONS)
    first_column = chart._integrated_list.controls[0]
    assert first_column.col == {"xs": 12, "sm": 6, "md": 6, "lg": 4, "xl": 3}
    assert first_column.width is None

    first_card = first_column.content.content
    assert first_card.height == catalog_view._CARD_HEIGHT
    assert first_card.width == float("inf")
    assert first_card.expand is None
    assert first_card.tooltip == (
        "Integrated · internally modeled · external verification not implied"
    )
    header = first_card.content.controls[0]
    chip = header.controls[1]
    assert isinstance(chip, ft.Container)
    assert chip.content.value == "INTEGRATED"
    assert chip.content.size == 9
    front = first_card.content
    product_section = front.controls[1]
    assert product_section.controls[0].value == "Water"
    assert product_section.controls[1].height == 104
    assert product_section.controls[1].content.value == "Loading product photo..."
    assert product_section.controls[2].controls[1].content == "Image source"
    assert not any(
        isinstance(control, ft.Text)
        and "2H₂ + O₂" in (control.value or "")
        for control in front.controls
    )
    assert not any(
        isinstance(control, ft.Text) and control.value == "PRODUCTS"
        for control in front.controls
    )

    chart._refresh_integrated_catalog("water")
    assert len(chart._integrated_list.controls) == 1
    assert chart._integrated_list.controls[0].content.content.data == "water-synthesis"

    chart._refresh_integrated_catalog("2H₂ + O₂")
    assert len(chart._integrated_list.controls) == 1
    assert chart._integrated_list.controls[0].content.content.data == "water-synthesis"

    chart._refresh_integrated_catalog("no-such-reaction")
    assert len(chart._integrated_list.controls) == 1
    assert isinstance(chart._integrated_list.controls[0], ft.Text)
    assert chart._integrated_list.controls[0].value == (
        "No integrated models match this search."
    )


def test_reaction_card_flips_to_compact_details_and_lab_action_resets_all_faces():
    opened_reactions = []
    chart = Chart(on_open_in_lab=opened_reactions.append)
    wrapper = next(item for item in chart._integrated_list.controls if item.data == "water-synthesis")
    gesture = wrapper.content
    state = chart._reaction_states["water-synthesis"]
    assert state.back is None

    gesture.on_tap(None)
    assert state.flipped is True
    assert state.card.height == catalog_view._CARD_HEIGHT
    assert state.card.tooltip is None
    back = state.card.content
    assert isinstance(back, ft.Column)
    reactants = back.controls[1].controls[1]
    assert [chip.content.value for chip in reactants.controls] == ["H × 4", "O × 2"]
    assert back.controls[2].controls[1].value.startswith("Requires ignition")
    assert len(back.controls) == 4
    assert not any(
        isinstance(control, ft.Text) and "2H₂ + O₂" in (control.value or "")
        for control in back.controls
    )
    assert back.controls[-1].content == "Open in Laboratory"

    back.controls[-1].on_click(None)
    assert opened_reactions == ["water-synthesis"]
    assert state.flipped is False
    assert state.card.height == catalog_view._CARD_HEIGHT
    assert chart._flipped_reaction_id is None

    gesture.on_tap(None)
    state.back.controls[0].controls[1].on_click(None)
    assert state.flipped is False
    gesture.on_tap(None)
    gesture.on_tap(None)
    assert state.flipped is False

    read_only = Chart()
    read_only_wrapper = next(item for item in read_only._integrated_list.controls if item.data == "water-synthesis")
    read_only_wrapper.content.on_tap(None)
    read_only_back = read_only._reaction_states["water-synthesis"].back
    assert not any(isinstance(control, ft.OutlinedButton) for control in read_only_back.controls)


def test_reaction_flip_runs_in_two_halves_and_ignores_taps_while_busy(monkeypatch):
    class FakePage:
        services = []
        def __init__(self):
            self.tasks = []
            self.update_calls = 0
        def run_task(self, handler, *args):
            self.tasks.append(handler(*args))
        def update(self):
            self.update_calls += 1

    monkeypatch.setattr(catalog_view, "_FLIP_HALF_MS", 0)
    page = FakePage()
    chart = Chart(page)
    chart_update_calls = 0
    card_update_calls = 0
    def count_chart_update():
        nonlocal chart_update_calls
        chart_update_calls += 1
    chart.update = count_chart_update

    wrapper = next(item for item in chart._integrated_list.controls if item.data == "water-synthesis")
    state = chart._reaction_states["water-synthesis"]
    def count_card_update():
        nonlocal card_update_calls
        card_update_calls += 1
    state.card.update = count_card_update

    wrapper.content.on_tap(None)
    assert state.angle == 0
    assert state.flipped is False
    assert state.busy is True
    assert len(page.tasks) == 1
    chart._on_reaction_card_hover(SimpleNamespace(control=state.card, data="true"))
    wrapper.content.on_tap(None)
    assert len(page.tasks) == 1

    asyncio.run(page.tasks.pop(0))
    assert state.flipped is True
    assert state.busy is False
    assert state.angle == pytest.approx(catalog_view.pi)
    assert state.card.height == catalog_view._CARD_HEIGHT
    assert card_update_calls >= 1
    assert chart_update_calls == 0
    assert page.update_calls == 0

def test_only_one_reaction_is_flipped_and_refresh_clears_flip_state():
    chart = Chart()
    wrappers = {item.data: item for item in chart._integrated_list.controls}
    first_id = "water-synthesis"
    second_id = next(item.id for item in KNOWN_REACTIONS if item.id != first_id)
    wrappers[first_id].content.on_tap(None)
    assert chart._reaction_states[first_id].flipped is True
    wrappers[second_id].content.on_tap(None)
    assert chart._reaction_states[first_id].flipped is False
    assert chart._reaction_states[first_id].card.height == catalog_view._CARD_HEIGHT
    assert chart._reaction_states[second_id].flipped is True
    assert chart._flipped_reaction_id == second_id

    chart._refresh_integrated_catalog("")
    assert chart._flipped_reaction_id is None
    assert all(not state.flipped for state in chart._reaction_states.values())


def test_reaction_hover_and_flip_do_not_refresh_chart_or_page():
    class FakePage:
        services = []
        def __init__(self):
            self.update_calls = 0
        def update(self):
            self.update_calls += 1
        def run_task(self, handler, *args):
            asyncio.run(handler(*args))

    page = FakePage()
    chart = Chart(page)
    chart_update_calls = 0
    card_update_calls = 0
    def count_chart_update():
        nonlocal chart_update_calls
        chart_update_calls += 1
    chart.update = count_chart_update

    wrapper = next(item for item in chart._integrated_list.controls if item.data == "water-synthesis")
    card = wrapper.content.content
    original_card_ids = [id(item) for item in chart._integrated_list.controls]
    def count_card_update():
        nonlocal card_update_calls
        card_update_calls += 1
    card.update = count_card_update

    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="true"))
    assert card_update_calls == 1
    assert card.height == catalog_view._CARD_HEIGHT
    wrapper.content.on_tap(None)
    assert chart._reaction_states["water-synthesis"].flipped is True
    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="false"))
    assert card_update_calls == 1
    assert [id(item) for item in chart._integrated_list.controls] == original_card_ids
    assert chart_update_calls == 0
    assert page.update_calls == 0



def test_user_reference_catalog_entries_wrap_and_never_offer_laboratory_action(
    monkeypatch, tmp_path
):
    _use_temp_home(monkeypatch, tmp_path)
    import_catalog_data(_sample_payload())
    chart = Chart()

    assert len(chart._catalog_entry_rows) == 1
    entry_row = chart._catalog_entry_rows[0]
    assert isinstance(entry_row, ft.Row)
    assert entry_row.wrap is True
    assert len(entry_row.controls) == 1
    entry_card = entry_row.controls[0]
    assert isinstance(entry_card, ft.Container)
    assert not hasattr(entry_card, "on_open_in_lab")
    assert not any(
        isinstance(control, (ft.TextButton, ft.OutlinedButton))
        and control.content == "Open in Laboratory"
        for control in entry_card.content.controls
    )


def test_file_picker_service_is_registered_for_chart_route(monkeypatch, tmp_path):
    _use_temp_home(monkeypatch, tmp_path)

    class FakePage:
        services = []

    page = FakePage()
    chart = Chart(page)

    assert len(page.services) == 1
    assert page.services[0] is chart._file_picker
    assert chart._file_import_controls()
    assert chart._file_export_controls()




def test_chart_size_change_skips_redundant_and_empty_catalog_refreshes():
    chart = Chart()
    update_calls = 0

    def count_update():
        nonlocal update_calls
        update_calls += 1

    chart.update = count_update
    chart._available_width = 600

    chart._on_chart_size_change(SimpleNamespace(width=640, height=500))
    chart._on_chart_size_change(SimpleNamespace(width=641, height=520))
    chart._on_chart_size_change(SimpleNamespace(width=642, height=520))

    assert chart._available_width == 602
    assert update_calls == 0


def test_chart_size_change_updates_only_catalog_rows_after_two_pixel_change(
    monkeypatch, tmp_path
):
    _use_temp_home(monkeypatch, tmp_path)
    import_catalog_data(_sample_payload())
    chart = Chart()
    chart._available_width = 600
    chart_update_calls = 0
    row_update_calls = 0

    def count_chart_update():
        nonlocal chart_update_calls
        chart_update_calls += 1

    def count_row_update():
        nonlocal row_update_calls
        row_update_calls += 1

    chart.update = count_chart_update
    for row in chart._catalog_entry_rows:
        row.update = count_row_update

    chart._on_chart_size_change(SimpleNamespace(width=641, height=500))
    assert chart_update_calls == 0
    assert row_update_calls == 0

    chart._on_chart_size_change(SimpleNamespace(width=642, height=500))
    assert chart_update_calls == 0
    assert row_update_calls == 1
