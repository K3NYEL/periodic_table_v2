import json
from pathlib import Path
from types import SimpleNamespace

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



def test_integrated_reactions_render_in_responsive_row_and_search_by_name_or_equation():
    chart = Chart()

    assert isinstance(chart._integrated_list, ft.ResponsiveRow)
    assert len(chart._integrated_list.controls) == len(KNOWN_REACTIONS)
    first_column = chart._integrated_list.controls[0]
    assert first_column.col == {"xs": 12, "sm": 6, "md": 4, "xl": 3}
    assert first_column.width is None

    first_card = first_column.content.content
    assert first_card.height == 88
    assert first_card.width == float("inf")
    assert first_card.expand is None
    assert first_card.tooltip == (
        "Integrated · internally modeled · external verification not implied"
    )
    chip = first_card.content.controls[2]
    assert isinstance(chip, ft.Container)
    assert chip.content.value == "Integrated"
    assert chip.content.size == 11
    assert not any(
        isinstance(control, ft.Text)
        and "external verification not implied" in (control.value or "")
        for control in first_card.content.controls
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


def test_integrated_reaction_card_opens_compact_chip_detail_and_offers_optional_lab_action():
    class FakePage:
        width = 440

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
        item.content.content
        for item in chart._integrated_list.controls
        if item.content.content.data == "water-synthesis"
    )

    gesture = next(
        item.content
        for item in chart._integrated_list.controls
        if item.content.content.data == "water-synthesis"
    )
    gesture.on_tap(None)

    dialog = page.dialog
    assert isinstance(dialog, ft.AlertDialog)
    assert dialog.title.value == "Water synthesis"
    assert isinstance(dialog.content, ft.Container)
    assert dialog.content.width == 392
    details = dialog.content.content
    assert isinstance(details, ft.Column)
    assert details.tight is True
    assert details.expand is None
    assert details.height is None
    assert details.controls[0].value == "2H₂ + O₂ → 2H₂O"

    reactants = details.controls[1].controls[1]
    products = details.controls[2].controls[1]
    assert isinstance(reactants, ft.Row) and reactants.wrap is True
    assert isinstance(products, ft.Row) and products.wrap is True
    assert [chip.content.value for chip in reactants.controls] == ["H × 4", "O × 2"]
    assert [chip.content.value for chip in products.controls] == ["2 × H₂O"]
    assert details.controls[3].controls[1].value.startswith("Requires ignition")
    assert dialog.actions_alignment == ft.MainAxisAlignment.END
    assert dialog.content_padding == 20
    assert dialog.actions_padding == 16
    assert len(dialog.actions) == 2
    assert dialog.actions[1].content == "Open in Laboratory"
    dialog.actions[1].on_click(None)
    assert opened_reactions == ["water-synthesis"]

    page_without_callback = FakePage()
    read_only_chart = Chart(page_without_callback)
    read_only_chart._integrated_list.controls[0].content.on_tap(None)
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



def test_reaction_dialog_and_hover_do_not_refresh_chart_or_page():
    class FakePage:
        width = 440

        def __init__(self):
            self.services = []
            self.dialog = None
            self.show_dialog_calls = 0
            self.pop_dialog_calls = 0
            self.update_calls = 0

        def show_dialog(self, dialog):
            self.show_dialog_calls += 1
            self.dialog = dialog

        def pop_dialog(self):
            self.pop_dialog_calls += 1
            dialog = self.dialog
            self.dialog = None
            if dialog is not None and dialog.on_dismiss is not None:
                dialog.on_dismiss(None)

        def dismiss_dialog(self):
            dialog = self.dialog
            self.dialog = None
            if dialog is not None and dialog.on_dismiss is not None:
                dialog.on_dismiss(None)

        def update(self):
            self.update_calls += 1

    page = FakePage()
    chart = Chart(page)
    chart_update_calls = 0
    card_update_calls = 0

    def count_chart_update():
        nonlocal chart_update_calls
        chart_update_calls += 1

    def count_card_update():
        nonlocal card_update_calls
        card_update_calls += 1

    chart.update = count_chart_update
    wrapper = next(
        item
        for item in chart._integrated_list.controls
        if item.content.content.data == "water-synthesis"
    )
    gesture = wrapper.content
    card = gesture.content
    card.update = count_card_update
    original_card_ids = [id(item) for item in chart._integrated_list.controls]

    chart._available_width = 600
    chart._on_chart_size_change(SimpleNamespace(width=640, height=500))
    assert chart_update_calls == 0

    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="true"))
    assert card_update_calls == 1
    assert card.height == 88

    gesture.on_tap(None)
    chart._on_chart_size_change(SimpleNamespace(width=641, height=360))
    assert chart_update_calls == 0
    assert page.show_dialog_calls == 1
    assert chart_update_calls == 0
    assert page.update_calls == 0
    assert card.height == 88

    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="false"))
    assert card_update_calls == 1

    page.dialog.actions[0].on_click(None)
    assert page.pop_dialog_calls == 1
    assert chart._dialog_open is False
    chart._on_chart_size_change(SimpleNamespace(width=639, height=500))
    assert chart_update_calls == 0
    assert page.update_calls == 0

    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="false"))
    assert card_update_calls == 2
    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="false"))
    assert card_update_calls == 2
    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="true"))
    assert card_update_calls == 3
    chart._on_reaction_card_hover(SimpleNamespace(control=card, data="true"))
    assert card_update_calls == 3

    assert card.height == 88
    assert [id(item) for item in chart._integrated_list.controls] == original_card_ids
    assert chart_update_calls == 0
    assert page.update_calls == 0


def test_dismissing_reaction_dialog_outside_clears_dialog_guard_without_updates():
    class FakePage:
        width = 440

        def __init__(self):
            self.services = []
            self.dialog = None
            self.update_calls = 0

        def show_dialog(self, dialog):
            self.dialog = dialog

        def dismiss_dialog(self):
            dialog = self.dialog
            self.dialog = None
            if dialog is not None and dialog.on_dismiss is not None:
                dialog.on_dismiss(None)

        def update(self):
            self.update_calls += 1

    page = FakePage()
    chart = Chart(page)
    chart.update = lambda: pytest.fail("Chart.update must not run on dialog dismiss")
    reaction = next(item for item in KNOWN_REACTIONS if item.id == "water-synthesis")

    chart._show_reaction_details(reaction)
    assert chart._dialog_open is True
    page.dismiss_dialog()

    assert chart._dialog_open is False
    assert page.dialog is None
    assert page.update_calls == 0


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
