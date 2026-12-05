import json
from pathlib import Path

import flet as ft
import pytest

from components.view.chart_view import Chart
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
    assert main_content.content.content.controls[0].content.value == "Catalog"



def test_integrated_reactions_render_in_a_wrapping_grid_and_search_by_name_or_equation():
    chart = Chart()

    assert isinstance(chart._integrated_list, ft.Row)
    assert chart._integrated_list.wrap is True
    assert len(chart._integrated_list.controls) == len(KNOWN_REACTIONS)
    assert all(
        isinstance(card, ft.GestureDetector)
        for card in chart._integrated_list.controls
    )
    assert chart._integrated_list.controls[0].content.width == 320

    chart._refresh_integrated_catalog("water")
    assert len(chart._integrated_list.controls) == 1
    assert chart._integrated_list.controls[0].data == "water-synthesis"

    chart._refresh_integrated_catalog("2H₂ + O₂")
    assert len(chart._integrated_list.controls) == 1
    assert chart._integrated_list.controls[0].data == "water-synthesis"

    chart._refresh_integrated_catalog("no-such-reaction")
    assert len(chart._integrated_list.controls) == 1
    assert isinstance(chart._integrated_list.controls[0], ft.Text)
    assert chart._integrated_list.controls[0].value == (
        "No integrated models match this search."
    )


def test_integrated_reaction_card_opens_details_and_offers_optional_lab_action():
    class FakePage:
        def __init__(self):
            self.services = []
            self.dialog = None

        def show_dialog(self, dialog):
            self.dialog = dialog

        def pop_dialog(self):
            self.dialog = None

    page = FakePage()
    opened_reactions = []
    chart = Chart(page, on_open_in_lab=opened_reactions.append)
    card = next(
        item
        for item in chart._integrated_list.controls
        if item.data == "water-synthesis"
    )

    card.on_click(None)

    dialog = page.dialog
    assert isinstance(dialog, ft.AlertDialog)
    assert dialog.title.value == "Water synthesis"
    detail_text = [
        control.value
        for control in dialog.content.controls
        if isinstance(control, ft.Text)
    ]
    assert "2H₂ + O₂ → 2H₂O" in detail_text
    assert "H × 4, O × 2" in detail_text
    assert "2 × H₂O" in detail_text
    assert "Requires ignition" in detail_text[-1]
    assert len(dialog.actions) == 2
    assert dialog.actions[1].content == "Open in Laboratory"
    dialog.actions[1].on_click(None)
    assert opened_reactions == ["water-synthesis"]

    page_without_callback = FakePage()
    read_only_chart = Chart(page_without_callback)
    card = read_only_chart._integrated_list.controls[0]
    card.on_click(None)
    assert len(page_without_callback.dialog.actions) == 1
    assert page_without_callback.dialog.actions[0].content == "Close"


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
