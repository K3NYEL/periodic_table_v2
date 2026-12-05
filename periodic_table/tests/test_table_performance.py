from dataclasses import fields, is_dataclass
from types import SimpleNamespace

import flet as ft

from pages.table.view import Table
from periodic_app import _app
from shared.element_grid import ElementGrid


def _walk(root):
    stack = [root]
    seen = set()
    while stack:
        control = stack.pop()
        if control is None or id(control) in seen or not hasattr(control, "_i"):
            continue
        seen.add(id(control))
        yield control
        children = list(getattr(control, "controls", None) or [])
        content = getattr(control, "content", None)
        if content is not None:
            children.append(content)
        stack.extend(children)


def _freeze(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "_i"):
        return ("control", id(value))
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, dict):
        return tuple(sorted((str(key), _freeze(item)) for key, item in value.items()))
    if is_dataclass(value):
        return tuple((field.name, _freeze(getattr(value, field.name))) for field in fields(value))
    return repr(value)


def _snapshot(root):
    result = {}
    for control in _walk(root):
        values = (
            {field.name: getattr(control, field.name) for field in fields(control)}
            if is_dataclass(control)
            else vars(control)
        )
        result[id(control)] = {name: _freeze(value) for name, value in values.items()}
    return result


def _changed_properties(before, after):
    changed = 0
    for control_id, values in before.items():
        if control_id not in after:
            continue
        for name, value in values.items():
            if after[control_id].get(name) != value:
                changed += 1
    return changed


def test_table_control_count_stays_below_seven_hundred():
    table = Table(initial_width=1280)
    assert sum(1 for _ in _walk(table)) < 700


def test_initial_layout_is_applied_before_first_size_event():
    grid = ElementGrid(initial_width=1200)
    updates = []
    grid.update = lambda: updates.append(True)
    before = _snapshot(grid)
    grid._on_layout_size_change(SimpleNamespace(width=1200, height=700))
    after = _snapshot(grid)
    assert grid._cell_width > 0
    assert _changed_properties(before, after) <= 100
    assert updates == []


def test_cells_have_no_per_cell_animations():
    grid = ElementGrid(initial_width=1200)
    assert all(cell.animate_scale is None for cell in grid._cells.values())
    assert all(cell.animate_opacity is None for cell in grid._cells.values())
    assert all(cell.scale is None for cell in grid._cells.values())


def test_unchanged_or_subpixel_width_does_not_update_grid():
    grid = ElementGrid(initial_width=1200)
    updates = []
    grid.update = lambda: updates.append(True)
    grid._on_layout_size_change(SimpleNamespace(width=1200, height=700))
    grid._on_layout_size_change(SimpleNamespace(width=1200.5, height=700))
    assert updates == []


def test_table_entry_fade_updates_one_table_without_duplicate_children():
    class FakePage:
        def __init__(self):
            self.route = "/"
            self.width = 1280
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None

        def navigate(self, route):
            self.route = route
            self.on_route_change()

        def update(self):
            pass

    page = FakePage()
    _app(page)
    page.navigate("/table")
    main_content = page.views[0].controls[0].controls[1]
    table = main_content.content
    assert isinstance(table, Table)
    assert table.opacity == 0
    assert table.animate_opacity.duration <= 150
    assert sum(isinstance(control, Table) for control in _walk(main_content)) == 1
    updates = []
    table.update = lambda: updates.append(True)
    table.did_mount()
    assert table.opacity == 1
    assert updates == [True]


def test_table_without_entry_animation_is_never_hidden():
    table = Table(initial_width=1280, entry_animation_ms=0)
    assert table.opacity != 0
    assert table.animate_opacity is None


def test_table_route_uses_a_real_mount_reveal_lifecycle():
    class FakePage:
        def __init__(self):
            self.route = "/"
            self.width = 1280
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None

        def navigate(self, route):
            self.route = route
            self.on_route_change()

        def update(self):
            pass

    page = FakePage()
    _app(page)
    page.navigate("/table")
    main_content = page.views[0].controls[0].controls[1]
    table = main_content.content

    assert isinstance(table, Table)
    assert Table.did_mount is not ft.Container.did_mount
    assert table.opacity == 0
    assert table.animate_opacity.duration <= 150


def test_app_controls_do_not_receive_unknown_on_events():
    class FakePage:
        def __init__(self):
            self.route = "/"
            self.width = 1280
            self.views = []
            self.title = ""
            self.padding = 0
            self.on_route_change = None

        def navigate(self, route):
            self.route = route
            self.on_route_change()

        def update(self):
            pass

    page = FakePage()
    _app(page)
    page.navigate("/table")

    invalid_assignments = []
    for control in _walk(page.views[0]):
        declared_fields = set(getattr(type(control), "__dataclass_fields__", {}))
        for name, value in vars(control).items():
            if name.startswith("on_") and value is not None and name not in declared_fields:
                invalid_assignments.append((type(control).__name__, name))

    assert invalid_assignments == []


def test_selection_and_filters_keep_the_same_cell_and_properties_controls():
    grid = ElementGrid()
    cell_ids = {number: id(cell) for number, cell in grid._cells.items()}
    properties_content_id = id(grid._properties_panel.content)
    grid.update = lambda: None
    grid.select_element(8)
    grid.set_category("Nonmetal")
    grid.set_query("oxygen")
    assert {number: id(cell) for number, cell in grid._cells.items()} == cell_ids
    assert id(grid._properties_panel.content) == properties_content_id
    assert grid._selected_number == 8
