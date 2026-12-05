from pathlib import Path
import re
from types import SimpleNamespace

import flet as ft

from shared.element_categories import (
    CATEGORY_COLORS,
    CATEGORY_COLORS_LIGHT,
    PHASES,
    STATE_COLORS_DARK,
    STATE_COLORS_LIGHT,
    category_color,
    state_color,
)
from shared.element_grid import ElementGrid
from shared.theme import is_dark


def test_category_and_state_palettes_cover_all_values_and_differ_by_theme():
    assert set(CATEGORY_COLORS_LIGHT) == set(CATEGORY_COLORS)
    assert set(STATE_COLORS_LIGHT) == set(STATE_COLORS_DARK) == set(PHASES)

    for category in CATEGORY_COLORS:
        assert category_color(category, True) == CATEGORY_COLORS[category]
        assert category_color(category, False) == CATEGORY_COLORS_LIGHT[category]
        assert category_color(category, True) != category_color(category, False)

    for phase in PHASES:
        assert state_color(phase, True) == STATE_COLORS_DARK[phase]
        assert state_color(phase, False) == STATE_COLORS_LIGHT[phase]
        if phase != "Unknown":
            assert state_color(phase, True) != state_color(phase, False)


def test_is_dark_resolves_explicit_and_system_modes():
    page = SimpleNamespace(
        theme_mode=ft.ThemeMode.DARK,
        platform_brightness=ft.Brightness.LIGHT,
    )
    assert is_dark(page) is True

    page.theme_mode = ft.ThemeMode.LIGHT
    assert is_dark(page) is False

    page.theme_mode = ft.ThemeMode.SYSTEM
    page.platform_brightness = ft.Brightness.DARK
    assert is_dark(page) is True
    page.platform_brightness = ft.Brightness.LIGHT
    assert is_dark(page) is False


def test_element_grid_apply_theme_recolors_existing_cells_without_rebuilding():
    grid = ElementGrid(is_dark=True)
    grid.update = lambda: None
    cell = grid._cells[1]
    text = grid._cell_texts[1]
    cell_identity = id(cell)
    text_identity = id(text)

    grid.apply_theme(False)

    assert grid._is_dark is False
    assert grid._cells[1] is cell
    assert grid._cell_texts[1] is text
    assert id(grid._cells[1]) == cell_identity
    assert id(grid._cell_texts[1]) == text_identity
    assert cell.bgcolor == CATEGORY_COLORS_LIGHT["Nonmetal"]
    assert text.spans[0].style.color == "#1F2937"
    assert text.spans[2].style.color == "#1F2937"
    assert text.spans[1].style.color == STATE_COLORS_LIGHT["Gas"]

    grid.apply_theme(True)
    assert cell.bgcolor == CATEGORY_COLORS["Nonmetal"]
    assert text.spans[0].style.color == "#CBD5E1"
    assert text.spans[2].style.color == "#D1D5DB"
    assert text.spans[1].style.color == STATE_COLORS_DARK["Gas"]


def test_source_has_no_inline_hex_colors_outside_palette_modules():
    source_root = Path(__file__).resolve().parents[1] / "src"
    allowed = {
        Path("shared/element_categories.py"),
        Path("shared/theme.py"),
    }
    pattern = re.compile(r"""["']#[0-9A-Fa-f]{6}["']""")
    violations = []

    for source_file in source_root.rglob("*.py"):
        relative_path = source_file.relative_to(source_root)
        if relative_path in allowed:
            continue
        for line_number, line in enumerate(
            source_file.read_text(encoding="utf-8").splitlines(),
            start=1,
        ):
            if pattern.search(line):
                violations.append(f"{relative_path}:{line_number}: {line.strip()}")

    assert not violations, "Inline hex colors found:\\n" + "\\n".join(violations)
