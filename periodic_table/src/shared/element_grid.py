import asyncio
from collections.abc import Callable

import flet as ft

from domain.elements import ELEMENTS_BY_NUMBER, ElementInfo, _PERIOD_LAYOUT
from shared.element_search import build_entry, score
from shared.element_categories import (
    CELL_NAME_TEXT_DARK,
    CELL_NUMBER_TEXT_DARK,
    CELL_TEXT_LIGHT,
    category_color,
    state_color,
)



_CELL_WIDTH = 58
_CELL_HEIGHT = 68
_CELL_SPACING = 0
_TABLE_WIDTH = 18 * _CELL_WIDTH + 17 * _CELL_SPACING
_SIDE_BY_SIDE_MIN_WIDTH = 900
_TABLE_MIN_WIDTH = 612



def _create_placeholder(
    label: str,
    width: float = _CELL_WIDTH,
    height: float = _CELL_HEIGHT,
    font_scale: float = 1.0,
) -> tuple[ft.Container, ft.Text]:
    series = "Lanthanides" if label == "57-71" else "Actinides"
    text = ft.Text(
        label,
        size=max(6, round(9 * font_scale)),
        color=ft.Colors.ON_SURFACE,
        text_align=ft.TextAlign.CENTER,
    )
    return ft.Container(
        content=text,
        width=width,
        height=height,
        alignment=ft.Alignment.CENTER,
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        border_radius=6,
        tooltip=series,
    ), text


class ElementGrid(ft.Container):
    def __init__(
        self,
        properties_expanded: bool = True,
        on_element_selected: Callable[[int], None] | None = None,
        initial_selection: int | None = 1,
        on_open_in_lab: Callable[[int], None] | None = None,
        initial_width: float = 0,
        is_dark: bool = True,
    ):
        self._is_dark = is_dark
        self._category_filter: str | None = None
        self._query = ""
        self._allow_empty_selection = initial_selection is None
        self._selected_number = initial_selection
        self._on_element_selected = on_element_selected
        self._on_open_in_lab = on_open_in_lab
        self._elements = ELEMENTS_BY_NUMBER
        self._search_index = {
            number: build_entry(element)
            for number, element in self._elements.items()
        }
        self._cells: dict[int, ft.Container] = {}
        self._cell_texts: dict[int, ft.Text] = {}
        self._hovered_number: int | None = None
        self._sized_cells: list[ft.Container] = []
        self._group_header_cells: list[ft.Container] = []
        self._group_header_texts: list[ft.Text] = []
        self._placeholder_texts: list[ft.Text] = []
        self._table_rows: list[ft.Row] = []
        self._matching_numbers = set(self._elements)
        self._properties_expanded = properties_expanded
        self._warning_task_generation = 0
        self._available_width = max(0, round(initial_width, 1))
        side_by_side = properties_expanded and self._available_width >= _SIDE_BY_SIDE_MIN_WIDTH
        self._layout_state = (side_by_side, properties_expanded)
        (
            self._cell_width,
            self._cell_height,
            self._cell_spacing,
            self._font_scale,
        ) = self._calculate_geometry(self._available_width, side_by_side)
        self._number_style = ft.TextStyle(
            size=max(6, round(9 * self._font_scale)),
            color=CELL_NUMBER_TEXT_DARK if self._is_dark else CELL_TEXT_LIGHT,
        )
        self._name_style = ft.TextStyle(
            size=max(7, round(10 * self._font_scale)),
            color=CELL_NAME_TEXT_DARK if self._is_dark else CELL_TEXT_LIGHT,
        )
        self._symbol_styles = {
            phase: ft.TextStyle(
                size=max(14, round(20 * self._font_scale)),
                weight=ft.FontWeight.BOLD,
                color=state_color(phase, self._is_dark),
            )
            for phase in ("Solid", "Liquid", "Gas", "Unknown")
        }
        self._resize_signature = (
            side_by_side,
            self._cell_width,
            self._cell_height,
            self._cell_spacing,
            round(self._font_scale, 4),
        )
        self._cell_filter_state: dict[int, tuple[float, bool, bool]] = {}
        self._last_search_duration_ms = 0.0
        self._last_selection_duration_ms = 0.0
        self._properties_panel = ft.Container(
            content=self._properties_content(
                self._elements[initial_selection or 1]
            ),
            height=560,
            padding=16,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
        )
        self._table_column = ft.Container(
            content=self._create_table(),
            col=8 if side_by_side else 12,
            expand=True,
        )
        self._properties_status = ft.Text(
            "No matching elements",
            color=ft.Colors.ON_SURFACE_VARIANT,
            visible=False,
        )
        self._properties_column = ft.Container(
            content=ft.Column(
                controls=[self._properties_panel, self._properties_status],
                expand=True,
                spacing=0,
            ),
            col=4 if side_by_side else 12,
            visible=properties_expanded,
        )
        self._layout = ft.ResponsiveRow(
            controls=[
                self._table_column,
                self._properties_column,
            ],
            spacing=12,
            run_spacing=12,
            expand=True,
            on_size_change=self._on_layout_size_change,
        )

        self._vertical_scroll = ft.Column(
            controls=[self._layout],
            expand=True,
            scroll=(
                None if self._properties_expanded else ft.ScrollMode.AUTO
            ),
            spacing=0,
        )
        super().__init__(
            content=self._vertical_scroll,
            padding=20,
            expand=True,
        )

    def _create_table(self) -> ft.Row:
        group_header_cells = []
        for group in range(1, 19):
            label = ft.Text(
                str(group),
                size=max(7, round(10 * self._font_scale)),
                color=ft.Colors.ON_SURFACE_VARIANT,
                text_align=ft.TextAlign.CENTER,
            )
            header_cell = ft.Container(
                content=label,
                width=self._cell_width,
                height=20,
                alignment=ft.Alignment.CENTER,
            )
            group_header_cells.append(header_cell)
            self._group_header_cells.append(header_cell)
            self._group_header_texts.append(label)

        group_header = ft.Row(
            controls=group_header_cells,
            spacing=self._cell_spacing,
            tight=True,
        )

        period_rows = []
        for positions in _PERIOD_LAYOUT:
            cells = []
            for group in range(1, 19):
                number = positions.get(group)
                if number is None:
                    cell = ft.Container(width=self._cell_width, height=self._cell_height)
                    self._sized_cells.append(cell)
                elif number == -1:
                    cell, label = _create_placeholder("57-71", self._cell_width, self._cell_height, self._font_scale)
                    self._sized_cells.append(cell)
                    self._placeholder_texts.append(label)
                elif number == -2:
                    cell, label = _create_placeholder("89-103", self._cell_width, self._cell_height, self._font_scale)
                    self._sized_cells.append(cell)
                    self._placeholder_texts.append(label)
                else:
                    cell = self._create_element_cell(self._elements[number])
                cells.append(cell)

            period_rows.append(
                ft.Row(
                    controls=cells,
                    spacing=self._cell_spacing,
                    tight=True,
                )
            )

        self._table_rows = [group_header, *period_rows]
        table_controls: list[ft.Control] = []
        table_controls.append(group_header)
        for row in period_rows:
            table_controls.append(row)
        table_content = ft.Column(
            controls=table_controls,
            spacing=self._cell_spacing,
            width=self._cell_width * 18 + self._cell_spacing * 17,
        )
        self._table_content = table_content
        self._table_scroller = ft.Row(
            controls=[table_content],
            expand=True,
            scroll=ft.ScrollMode.AUTO if self._available_width < _TABLE_MIN_WIDTH else None,
        )
        return self._table_scroller

    def _create_element_cell(self, element: ElementInfo) -> ft.Container:
        cell_text = ft.Text(
            spans=[
                ft.TextSpan(
                    text=f"{element.number}\n",
                    style=self._number_style,
                ),
                ft.TextSpan(
                    text=f"{element.symbol}\n",
                    style=self._symbol_styles[element.phase],
                ),
                ft.TextSpan(
                    text=element.name,
                    style=self._name_style,
                ),
            ],
            width=self._cell_width - 8,
            max_lines=3,
            text_align=ft.TextAlign.CENTER,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        cell = ft.Container(
            content=cell_text,
            width=self._cell_width,
            height=self._cell_height,
            padding=max(2, round(4 * self._font_scale)),
            bgcolor=category_color(element.category, self._is_dark),
            border=ft.Border.all(
                2 if element.number == self._selected_number else 1,
                ft.Colors.PRIMARY
                if element.number == self._selected_number
                else ft.Colors.OUTLINE_VARIANT,
            ),
            tooltip=(
                f"{element.name} ({element.symbol}) - {element.weight}; "
                f"{element.category}; {element.phase} at room temperature"
            ),
            on_click=lambda _, number=element.number: self.select_element(number),
            on_hover=lambda event, number=element.number: self._on_cell_hover(event, number),
            data=element.number,
        )
        self._cells[element.number] = cell
        self._cell_texts[element.number] = cell_text
        self._sized_cells.append(cell)
        return cell

    def apply_theme(self, is_dark: bool) -> None:
        if self._is_dark == is_dark:
            return
        self._is_dark = is_dark
        number_color = CELL_NUMBER_TEXT_DARK if is_dark else CELL_TEXT_LIGHT
        name_color = CELL_NAME_TEXT_DARK if is_dark else CELL_TEXT_LIGHT
        self._number_style = ft.TextStyle(
            size=self._number_style.size,
            color=number_color,
        )
        self._name_style = ft.TextStyle(
            size=self._name_style.size,
            color=name_color,
        )
        for number, cell in self._cells.items():
            element = self._elements[number]
            cell.bgcolor = category_color(element.category, is_dark)
            text_control = self._cell_texts[number]
            text_control.spans[0].style = self._number_style
            text_control.spans[2].style = self._name_style
            text_control.spans[1].style = ft.TextStyle(
                size=self._symbol_styles[element.phase].size,
                weight=ft.FontWeight.BOLD,
                color=state_color(element.phase, is_dark),
            )
        for label in self._group_header_texts:
            label.color = ft.Colors.ON_SURFACE_VARIANT
        self._symbol_styles = {
            phase: ft.TextStyle(
                size=style.size,
                weight=ft.FontWeight.BOLD,
                color=state_color(phase, is_dark),
            )
            for phase, style in self._symbol_styles.items()
        }
        self._property_symbol.color = state_color(
            self._elements[self._selected_number or 1].phase,
            is_dark,
        )
        self._property_identity_badge.bgcolor = category_color(
            self._elements[self._selected_number or 1].category,
            is_dark,
        )
        for number in self._cells:
            self._update_cell_border(number)
        self.update()

    def _update_cell_border(self, number: int) -> None:
        is_active = number == self._selected_number or number == self._hovered_number
        self._cells[number].border = ft.Border.all(
            2 if is_active else 1,
            ft.Colors.PRIMARY if is_active else ft.Colors.OUTLINE_VARIANT,
        )

    def _on_cell_hover(self, event: ft.ControlEvent, number: int) -> None:
        is_entering = str(event.data).lower() == "true"
        if is_entering:
            self._hovered_number = number
        elif self._hovered_number == number:
            self._hovered_number = None

        # Reconcile every cell: hover enter/leave events can arrive out of order.
        for cell_number in self._cells:
            self._update_cell_border(cell_number)
        self.update()

    @staticmethod
    def _format_number(value: object, unit: str = "") -> str:
        if value is None:
            return "Not available"
        if isinstance(value, (int, float)):
            formatted = f"{value:g}"
        else:
            formatted = str(value)
        return f"{formatted} {unit}".strip()

    @staticmethod
    def _format_radius(value: object) -> str:
        if value is None:
            return "Not available"
        if isinstance(value, list):
            values = ", ".join(f"{item:g}" for item in value)
        else:
            values = str(value)
        return f"{values} pm"

    def _property_groups(
        self, element: ElementInfo
    ) -> tuple[list[tuple[str, str]], list[tuple[str, list[tuple[str, str]]]]]:
        data = element.properties
        missing = "Not available"

        def text_value(key: str) -> str:
            value = data.get(key)
            return str(value) if value not in (None, "") else missing

        def numeric_value(key: str, unit: str = "") -> str:
            return self._format_number(data.get(key), unit)

        def temperature_value(key: str) -> str:
            value = data.get(key)
            if value is None:
                return missing
            celsius = float(value) - 273.15
            return f"{float(value):g} K ({celsius:.2f} °C)"

        radii = data.get("atomic_radii")
        radii = radii if isinstance(radii, dict) else {}
        ionization = data.get("ionization_energies")
        if isinstance(ionization, list) and ionization:
            ionization_value = " · ".join(
                f"{index}: {value:g} kJ/mol"
                for index, value in enumerate(ionization, start=1)
                if isinstance(value, (int, float))
            ) or missing
        else:
            ionization_value = missing
        shells = data.get("shells")
        shell_value = " – ".join(str(value) for value in shells) if isinstance(shells, list) and shells else missing
        configuration = text_value("electron_configuration_semantic")
        full_configuration = text_value("electron_configuration")
        basic = [
            ("Atomic number", str(element.number)),
            ("Atomic weight", element.weight),
            ("Category", element.category),
            ("Phase", element.phase),
            ("Group", str(element.group) if element.group is not None else "f-block"),
            ("Period", str(element.period)),
            ("Block", element.block),
        ]
        groups = [
            ("Physical properties", [
                ("Appearance", text_value("appearance")),
                ("Density", numeric_value("density", str(data.get("density_unit") or "g/cm³"))),
                ("Melting point", temperature_value("melt")),
                ("Boiling point", temperature_value("boil")),
                ("Molar heat capacity", numeric_value("molar_heat", "J/(mol·K)")),
            ]),
            ("Electronic properties", [
                ("Electron configuration", configuration),
                ("Full electron configuration", full_configuration),
                ("Electron shells", shell_value),
                ("Electronegativity (Pauling)", numeric_value("electronegativity_pauling")),
                ("Electron affinity", numeric_value("electron_affinity", "kJ/mol")),
                ("Ionization energies", ionization_value),
            ]),
            ("Atomic radii", [
                ("Empirical radius", self._format_radius(radii.get("empirical"))),
                ("Calculated radius", self._format_radius(radii.get("calculated"))),
                ("Van der Waals radius", self._format_radius(radii.get("van_der_waals"))),
                ("Covalent radius (single)", self._format_radius(radii.get("covalent_single"))),
                ("Covalent radius (triple)", self._format_radius(radii.get("covalent_triple"))),
                ("Metallic radius", self._format_radius(radii.get("metallic"))),
            ]),
            ("Discovery", [
                ("Discovered by", text_value("discovered_by")),
                ("Named by", text_value("named_by")),
                ("Element color", f"#{data['cpk-hex']}" if data.get("cpk-hex") else missing),
            ]),
            ("Overview", [
                ("Summary", text_value("summary")),
            ]),
        ]
        return basic, groups

    def _properties_content(self, element: ElementInfo) -> ft.Column:
        self._property_symbol = ft.Text(
            element.symbol,
            size=30,
            weight=ft.FontWeight.BOLD,
            color=state_color(element.phase, self._is_dark),
        )
        self._property_name = ft.Text(
            element.name,
            size=20,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_SURFACE,
            expand=True,
        )
        self._property_category = ft.Text(
            element.category,
            size=13,
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        self._open_in_lab_button = (
            ft.IconButton(
                icon=ft.Icons.SCIENCE_ROUNDED,
                tooltip="Open in Laboratory",
                on_click=lambda _: self._on_open_in_lab(self._selected_number)
                if self._selected_number is not None
                else None,
            )
            if self._on_open_in_lab is not None
            else None
        )
        name_row_controls: list[ft.Control] = [self._property_name]
        if self._open_in_lab_button is not None:
            name_row_controls.append(self._open_in_lab_button)
        self._property_identity_badge = ft.Container(
            content=self._property_symbol,
            width=68,
            height=68,
            alignment=ft.Alignment.CENTER,
            bgcolor=category_color(element.category, self._is_dark),
            border_radius=10,
        )
        identity = ft.Row(
            controls=[
                self._property_identity_badge,
                ft.Column(
                    controls=[
                        ft.Row(
                            controls=name_row_controls,
                            vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=4,
                        ),
                        self._property_category,
                    ],
                    spacing=4,
                    expand=True,
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._property_value_texts: dict[str, ft.Text] = {}
        basic, groups = self._property_groups(element)
        properties_heading = ft.Row(
            controls=[
                ft.Text(
                    "Properties",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                ),
                ft.IconButton(
                    icon=ft.Icons.CLOSE,
                    tooltip="Close properties",
                    on_click=lambda _: self.set_properties_expanded(False),
                    icon_size=18,
                ),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._close_properties_button = properties_heading.controls[1]
        controls: list[ft.Control] = []

        def add_property(label: str, value: str) -> None:
            value_text = ft.Text(
                value,
                weight=ft.FontWeight.W_500,
                color=ft.Colors.ON_SURFACE,
                selectable=True,
                text_align=(
                    ft.TextAlign.LEFT if label == "Summary" else ft.TextAlign.RIGHT
                ),
            )
            self._property_value_texts[label] = value_text
            if label == "Summary":
                controls.extend([
                    ft.Text(label, color=ft.Colors.ON_SURFACE_VARIANT, weight=ft.FontWeight.W_600),
                    value_text,
                ])
            else:
                controls.append(
                    ft.Row(
                        controls=[
                            ft.Text(
                                label,
                                width=140,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                            ft.Container(
                                content=value_text,
                                expand=True,
                                alignment=ft.Alignment.CENTER_RIGHT,
                            ),
                        ],
                        spacing=12,
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )

        for label, value in basic:
            add_property(label, value)
        for section_title, properties in groups:
            controls.extend([
                ft.Divider(height=1),
                ft.Text(
                    section_title,
                    size=15,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                ),
            ])
            for label, value in properties:
                add_property(label, value)

        self._properties_scroll_content = ft.Column(
            controls=controls,
            spacing=12,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )
        identity_header = ft.Column(
            controls=[
                identity,
                ft.Divider(height=1),
            ],
            spacing=12,
        )
        self._properties_identity_header = identity_header
        self._repeat_selection_warning = ft.Text(
            "This element is already selected.",
            size=12,
            color=ft.Colors.RED,
            visible=False,
        )
        return ft.Column(
            controls=[
                properties_heading,
                identity_header,
                self._repeat_selection_warning,
                self._properties_scroll_content,
            ],
            spacing=12,
            expand=True,
        )

    def _update_properties_content(self, element: ElementInfo) -> None:
        self._property_symbol.value = element.symbol
        self._property_symbol.color = state_color(element.phase, self._is_dark)
        self._property_name.value = element.name
        self._property_category.value = element.category
        self._property_identity_badge.bgcolor = category_color(element.category, self._is_dark)
        basic, groups = self._property_groups(element)
        values = dict(basic)
        for _, properties in groups:
            values.update(properties)
        for label, value in values.items():
            value_text = self._property_value_texts[label]
            value_text.value = value
            value_text.text_align = (
                ft.TextAlign.LEFT if label == "Summary" else ft.TextAlign.RIGHT
            )

    def _score(self, number: int) -> int:
        element = self._elements[number]
        if (
            self._category_filter is not None
            and element.category != self._category_filter
        ):
            return 0
        if not self._query:
            return 1
        return score(self._query, self._search_index[number])

    def _matches(self, element: ElementInfo) -> bool:
        return self._score(element.number) > 0

    def _refresh_filters(self) -> None:
        from time import perf_counter

        started = perf_counter()
        scores = {
            number: self._score(number)
            for number in self._elements
        }
        matching_numbers = {
            number for number, value in scores.items() if value
        }
        # A two-letter exact symbol query should resolve to that element only.
        # Single-letter queries intentionally retain prefix matches.
        if len(self._query) == 2:
            exact_symbols = {
                number
                for number in matching_numbers
                if self._search_index[number].symbol == self._query
            }
            if exact_symbols:
                matching_numbers = exact_symbols
        self._matching_numbers = matching_numbers

        if not matching_numbers:
            self._selected_number = None
            self._properties_panel.visible = False
            self._properties_status.visible = True
        elif self._selected_number not in matching_numbers:
            if self._allow_empty_selection:
                self._selected_number = None
                self._properties_panel.visible = False
                self._properties_status.visible = True
            else:
                self._selected_number = max(
                    matching_numbers,
                    key=lambda number: (scores[number], -number),
                )
                self._properties_panel.visible = True
                self._properties_status.visible = False
                self._update_properties_content(self._elements[self._selected_number])
        else:
            self._properties_panel.visible = True
            self._properties_status.visible = False

        for number, cell in self._cells.items():
            is_match = number in matching_numbers
            is_selected = number == self._selected_number
            state = (1 if is_match else 0.18, is_selected, not is_match)
            if self._cell_filter_state.get(number) == state:
                continue
            cell.opacity = state[0]
            cell.disabled = state[2]
            cell.border = ft.Border.all(
                2 if is_selected else 1,
                ft.Colors.PRIMARY if is_selected else ft.Colors.OUTLINE_VARIANT,
            )
            self._cell_filter_state[number] = state

        self._last_search_duration_ms = (perf_counter() - started) * 1000
        self.update()

    def _on_layout_size_change(
        self,
        event: ft.LayoutSizeChangeEvent[ft.LayoutControl],
    ) -> None:
        width = max(0, round(event.width, 1))
        if abs(width - self._available_width) < 1:
            return
        self._available_width = width
        layout_changed = self._update_responsive_layout()
        resized = self._resize_table(force=layout_changed)
        next_scroll = ft.ScrollMode.AUTO if width < _TABLE_MIN_WIDTH else None
        scroll_changed = self._table_scroller.scroll != next_scroll
        if scroll_changed:
            self._table_scroller.scroll = next_scroll
        if resized or layout_changed or scroll_changed:
            self.update()

    def _update_responsive_layout(self) -> bool:
        side_by_side = (
            self._properties_expanded
            and self._available_width >= _SIDE_BY_SIDE_MIN_WIDTH
        )
        layout_state = (side_by_side, self._properties_expanded)
        if layout_state == self._layout_state:
            return False

        self._table_column.col = 8 if side_by_side else 12
        self._properties_column.col = 4 if side_by_side else 12
        self._properties_column.visible = self._properties_expanded
        self._layout_state = layout_state
        return True

    def _calculate_geometry(
        self, width: float, side_by_side: bool
    ) -> tuple[float, float, int, float]:
        if width <= 0:
            return _CELL_WIDTH, _CELL_HEIGHT, _CELL_SPACING, 1.0
        available_table_width = width * ((8 / 12) if side_by_side else 1)
        if side_by_side:
            available_table_width -= 12
        cell_width = max(34, (available_table_width - 17 * 2) / 18)
        spacing = max(2, min(_CELL_SPACING, round(cell_width * 4 / _CELL_WIDTH)))
        cell_width = max(34, (available_table_width - 17 * spacing) / 18)
        cell_width = round(cell_width, 1)
        cell_height = round(_CELL_HEIGHT * cell_width / _CELL_WIDTH)
        return cell_width, cell_height, spacing, cell_width / _CELL_WIDTH

    def _resize_table(self, force: bool = False) -> bool:
        if self._available_width <= 0:
            return False
        side_by_side = self._layout_state[0]
        cell_width, cell_height, spacing, font_scale = self._calculate_geometry(
            self._available_width, side_by_side
        )
        if self._cell_width and abs(cell_width - self._cell_width) < 2 and not force:
            return False
        signature = (side_by_side, cell_width, cell_height, spacing, round(font_scale, 4))
        if signature == self._resize_signature:
            return False
        self._resize_signature = signature
        self._cell_width = cell_width
        self._cell_height = cell_height
        self._cell_spacing = spacing
        self._font_scale = font_scale

        for cell in self._sized_cells:
            if cell.width != cell_width:
                cell.width = cell_width
            if cell.height != cell_height:
                cell.height = cell_height
        cell_padding = max(2, round(4 * font_scale))
        for cell in self._cells.values():
            if cell.padding != cell_padding:
                cell.padding = cell_padding
        for header_cell in self._group_header_cells:
            if header_cell.width != cell_width:
                header_cell.width = cell_width
        for label in self._group_header_texts:
            size = max(7, round(10 * font_scale))
            if label.size != size:
                label.size = size
        for label in self._placeholder_texts:
            size = max(6, round(9 * font_scale))
            if label.size != size:
                label.size = size
        number_size = max(6, round(9 * font_scale))
        symbol_size = max(14, round(20 * font_scale))
        name_size = max(7, round(10 * font_scale))
        if self._number_style.size != number_size:
            self._number_style = ft.TextStyle(size=number_size, color=(CELL_NUMBER_TEXT_DARK if self._is_dark else CELL_TEXT_LIGHT))
            for text_control in self._cell_texts.values():
                text_control.spans[0].style = self._number_style
        if self._name_style.size != name_size:
            self._name_style = ft.TextStyle(size=name_size, color=(CELL_NAME_TEXT_DARK if self._is_dark else CELL_TEXT_LIGHT))
            for text_control in self._cell_texts.values():
                text_control.spans[2].style = self._name_style
        if next(iter(self._symbol_styles.values())).size != symbol_size:
            self._symbol_styles = {
                phase: ft.TextStyle(
                    size=symbol_size,
                    weight=ft.FontWeight.BOLD,
                    color=state_color(phase, self._is_dark),
                )
                for phase in ("Solid", "Liquid", "Gas", "Unknown")
            }
            for number, text_control in self._cell_texts.items():
                text_control.spans[1].style = self._symbol_styles[self._elements[number].phase]
        for text_control in self._cell_texts.values():
            if text_control.width != cell_width - 8:
                text_control.width = cell_width - 8
        for row in self._table_rows:
            if row.spacing != spacing:
                row.spacing = spacing
        table_width = cell_width * 18 + spacing * 17
        if self._table_content.width != table_width:
            self._table_content.width = table_width
        if self._table_content.spacing != spacing:
            self._table_content.spacing = spacing
        return True

    async def _hide_repeat_selection_warning(self, generation: int) -> None:
        await asyncio.sleep(10)
        if (
            generation == self._warning_task_generation
            and self._repeat_selection_warning.visible
        ):
            self._repeat_selection_warning.visible = False
            self.update()

    def set_properties_expanded(self, expanded: bool) -> bool:
        if self._properties_expanded == expanded:
            return self._properties_expanded
        if not expanded:
            self._warning_task_generation += 1
            self._repeat_selection_warning.visible = False
        self._properties_expanded = expanded
        layout_changed = self._update_responsive_layout()
        self._resize_signature = None
        self._resize_table(force=layout_changed)
        self._vertical_scroll.scroll = (
            None if expanded else ft.ScrollMode.AUTO
        )
        self._table_scroller.scroll = (
            ft.ScrollMode.AUTO if self._available_width < _TABLE_MIN_WIDTH else None
        )
        self.update()
        return self._properties_expanded

    def toggle_properties(self) -> bool:
        return self.set_properties_expanded(not self._properties_expanded)

    def set_category(self, category: str | None) -> None:
        if category is not None and category not in {element.category for element in self._elements.values()}:
            raise ValueError(f"Unknown element category: {category}")
        self._category_filter = category
        self._refresh_filters()

    def set_query(self, query: str) -> None:
        self._query = query.strip().casefold()
        self._refresh_filters()

    def select_element(self, number: int) -> None:
        from time import perf_counter

        started = perf_counter()
        if number not in self._matching_numbers:
            raise ValueError(f"Element {number} is not available in the current view")
        previous_number = self._selected_number
        self._warning_task_generation += 1
        self._repeat_selection_warning.visible = number == previous_number
        if self._repeat_selection_warning.visible and self.page is not None:
            self.page.run_task(
                self._hide_repeat_selection_warning,
                self._warning_task_generation,
            )
        self._selected_number = number
        self._properties_panel.visible = True
        self._properties_status.visible = False
        self._update_properties_content(self._elements[number])
        if not self._properties_expanded:
            self.set_properties_expanded(True)
        for cell_number in {previous_number, number} - {None}:
            cell = self._cells[cell_number]
            is_selected = cell_number == number
            cell.border = ft.Border.all(
                2 if is_selected else 1,
                ft.Colors.PRIMARY if is_selected else ft.Colors.OUTLINE_VARIANT,
            )
            self._cell_filter_state[cell_number] = (
                1 if cell_number in self._matching_numbers else 0.18,
                is_selected,
                cell_number not in self._matching_numbers,
            )
        self._last_selection_duration_ms = (perf_counter() - started) * 1000
        self.update()
        if self._on_element_selected is not None:
            self._on_element_selected(number)

