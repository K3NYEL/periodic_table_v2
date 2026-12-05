from collections.abc import Callable

import flet as ft

from domain.elements import ELEMENTS_BY_NUMBER, ElementInfo, _PERIOD_LAYOUT
from shared.element_categories import CATEGORY_COLORS, PHASE_COLORS



_CELL_WIDTH = 58
_CELL_HEIGHT = 68
_CELL_SPACING = 0
_CELL_ANIMATION = ft.Animation(180, ft.AnimationCurve.EASE_IN_CUBIC)
_TABLE_WIDTH = 18 * _CELL_WIDTH + 17 * _CELL_SPACING
_TABLE_HEIGHT = 620
_SIDE_BY_SIDE_MIN_WIDTH = 900


@dataclass(frozen=True)
class ElementInfo:
    number: int
    symbol: str
    name: str
    weight: str
    group: int | None
    period: int
    block: str
    category: str
    phase: str


def _category_for(number: int, group: int) -> str:
    if 57 <= number <= 71:
        return "Lanthanoid"
    if 89 <= number <= 103:
        return "Actinoid"
    if number in _ALKALI_METALS:
        return "Alkali metal"
    if number in _ALKALINE_EARTH_METALS:
        return "Alkaline earth metal"
    if group == 18:
        return "Noble gas"
    if group == 17:
        return "Halogen"
    if group in range(3, 13):
        return "Transition metal"
    if number in _METALLOIDS:
        return "Metalloid"
    if number in _POST_TRANSITION_METALS:
        return "Post-transition metal"
    return "Nonmetal"


def _build_element_info() -> dict[int, ElementInfo]:
    elements = {}
    for row_index, positions in enumerate(_PERIOD_LAYOUT, start=1):
        period = 6 if row_index == 8 else 7 if row_index == 9 else row_index
        for group, number in positions.items():
            if number < 1:
                continue

            symbol, name, weight = _ELEMENTS[number - 1]
            is_f_block = 57 <= number <= 71 or 89 <= number <= 103
            category = _category_for(number, group)
            block = (
                "f"
                if is_f_block
                else "s"
                if group <= 2 or number in {1, 2}
                else "d"
                if group <= 12
                else "p"
            )
            phase = (
                "Unknown"
                if number > 103
                else "Gas"
                if number in _GASEOUS_ELEMENTS
                else "Liquid"
                if number in _LIQUID_ELEMENTS
                else "Solid"
            )
            elements[number] = ElementInfo(
                number=number,
                symbol=symbol,
                name=name,
                weight=weight,
                group=None if is_f_block else group,
                period=period,
                block=block,
                category=category,
                phase=phase,
            )
    return elements


ELEMENTS_BY_NUMBER = _build_element_info()


def _create_placeholder(label: str) -> tuple[ft.Container, ft.Text]:
    series = "Lanthanides" if label == "57-71" else "Actinides"
    text = ft.Text(
        label,
        size=9,
        color=ft.Colors.ON_SURFACE,
        text_align=ft.TextAlign.CENTER,
    )
    return ft.Container(
        content=text,
        width=_CELL_WIDTH,
        height=_CELL_HEIGHT,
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
    ):
        self._category_filter: str | None = None
        self._query = ""
        self._allow_empty_selection = initial_selection is None
        self._selected_number = initial_selection
        self._on_element_selected = on_element_selected
        self._on_open_in_lab = on_open_in_lab
        self._elements = ELEMENTS_BY_NUMBER
        self._cells: dict[int, ft.Container] = {}
        self._cell_texts: dict[int, tuple[ft.Text, ft.Text, ft.Text, ft.Text]] = {}
        self._cell_header_rows: list[ft.Row] = []
        self._sized_cells: list[ft.Container] = []
        self._group_header_cells: list[ft.Container] = []
        self._group_header_texts: list[ft.Text] = []
        self._placeholder_texts: list[ft.Text] = []
        self._table_rows: list[ft.Row] = []
        self._matching_numbers = set(self._elements)
        self._properties_expanded = properties_expanded
        self._available_width = 0
        self._layout_state = (False, properties_expanded)
        self._resize_signature = None
        self._cell_filter_state: dict[int, tuple[float, bool, bool]] = {}
        self._last_search_duration_ms = 0.0
        self._last_selection_duration_ms = 0.0
        self._properties_panel = ft.Container(
            content=self._properties_content(
                self._elements[initial_selection or 1]
            ),
            padding=16,
            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
        )
        self._table_column = ft.Container(
            content=self._create_table(),
            col=12,
            expand=True,
        )
        self._properties_column = ft.Container(
            content=self._properties_panel,
            col=12,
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
            scroll=ft.ScrollMode.AUTO,
            on_size_change=self._on_layout_size_change,
        )

        super().__init__(
            content=self._layout,
            padding=20,
            expand=True,
        )

    def _create_table(self) -> ft.Row:
        group_header_cells = []
        for group in range(1, 19):
            label = ft.Text(
                str(group),
                size=10,
                color="#CBD5E1",
                text_align=ft.TextAlign.CENTER,
            )
            header_cell = ft.Container(
                content=label,
                width=_CELL_WIDTH,
                height=20,
                alignment=ft.Alignment.CENTER,
            )
            group_header_cells.append(header_cell)
            self._group_header_cells.append(header_cell)
            self._group_header_texts.append(label)

        group_header = ft.Row(
            controls=group_header_cells,
            spacing=_CELL_SPACING,
            tight=True,
        )

        period_rows = []
        for positions in _PERIOD_LAYOUT:
            cells = []
            for group in range(1, 19):
                number = positions.get(group)
                if number is None:
                    cell = ft.Container(width=_CELL_WIDTH, height=_CELL_HEIGHT)
                    self._sized_cells.append(cell)
                elif number == -1:
                    cell, label = _create_placeholder("57-71")
                    self._sized_cells.append(cell)
                    self._placeholder_texts.append(label)
                elif number == -2:
                    cell, label = _create_placeholder("89-103")
                    self._sized_cells.append(cell)
                    self._placeholder_texts.append(label)
                else:
                    cell = self._create_element_cell(self._elements[number])
                cells.append(cell)

            period_rows.append(
                ft.Row(
                    controls=cells,
                    spacing=_CELL_SPACING,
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
            spacing=_CELL_SPACING,
            width=_TABLE_WIDTH,
            height=_TABLE_HEIGHT,
            scroll=ft.ScrollMode.AUTO,
        )
        self._table_content = table_content
        return ft.Row(
            controls=[table_content],
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )

    def _create_element_cell(self, element: ElementInfo) -> ft.Container:
        number_text = ft.Text(
            str(element.number),
            size=9,
            color="#CBD5E1",
            text_align=ft.TextAlign.LEFT,
        )
        weight_text = ft.Text(
            element.weight,
            size=8,
            color="#CBD5E1",
            text_align=ft.TextAlign.RIGHT,
        )
        atomic_details = ft.Row(
            controls=[number_text, weight_text],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=0,
            width=_CELL_WIDTH - 8,
        )
        self._cell_header_rows.append(atomic_details)
        symbol_text = ft.Text(
            element.symbol,
            size=20,
            weight=ft.FontWeight.BOLD,
            color=PHASE_COLORS[element.phase],
            width=_CELL_WIDTH - 8,
            text_align=ft.TextAlign.CENTER,
        )
        name_text = ft.Text(
            element.name,
            size=10,
            color="#D1D5DB",
            width=_CELL_WIDTH - 8,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
            text_align=ft.TextAlign.CENTER,
        )
        cell = ft.Container(
            content=ft.Column(
                controls=[atomic_details, symbol_text, name_text],
                spacing=0,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=_CELL_WIDTH,
            height=_CELL_HEIGHT,
            scale=1.025 if element.number == self._selected_number else 1,
            animate_scale=_CELL_ANIMATION,
            animate_opacity=_CELL_ANIMATION,
            padding=4,
            bgcolor=CATEGORY_COLORS[element.category],
            border=ft.Border.all(
                2 if element.number == self._selected_number else 1,
                ft.Colors.BLUE
                if element.number == self._selected_number
                else ft.Colors.BLACK_12,
            ),
            tooltip=(
                f"{element.name} ({element.symbol}) - {element.weight}; "
                f"{element.category}; {element.phase} at room temperature"
            ),
            on_click=lambda _, number=element.number: self.select_element(number),
            data=element.number,
        )
        self._cells[element.number] = cell
        self._cell_texts[element.number] = (
            number_text,
            symbol_text,
            name_text,
            weight_text,
        )
        self._sized_cells.append(cell)
        return cell

    def _properties_content(self, element: ElementInfo) -> ft.Column:
        identity = ft.Row(
            controls=[
                ft.Container(
                    content=ft.Text(
                        element.symbol,
                        size=30,
                        weight=ft.FontWeight.BOLD,
                        color=PHASE_COLORS[element.phase],
                    ),
                    width=68,
                    height=68,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=CATEGORY_COLORS[element.category],
                    border_radius=10,
                ),
                ft.Column(
                    controls=[
                        ft.Text(
                            element.name,
                            size=20,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.ON_SURFACE,
                        ),
                        ft.Text(
                            element.category,
                            size=13,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=4,
                    expand=True,
                ),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        group = str(element.group) if element.group is not None else "f-block"
        properties = (
            ("Atomic number", str(element.number)),
            ("Atomic weight", element.weight),
            ("Category", element.category),
            ("Phase", element.phase),
            ("Group", group),
            ("Period", str(element.period)),
            ("Block", element.block),
        )
        controls: list[ft.Control] = [
                ft.Text(
                    "Properties",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                ),
                identity,
                ft.Divider(height=1),
                *[
                    ft.Row(
                        controls=[
                            ft.Text(
                                label,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                            ft.Text(
                                value,
                                weight=ft.FontWeight.W_500,
                                color=ft.Colors.ON_SURFACE,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        spacing=12,
                    )
                    for label, value in properties
                ],
            ]
        if self._on_open_in_lab is not None:
            self._open_in_lab_button = ft.OutlinedButton(
                content="Open in Laboratory",
                icon=ft.Icons.SCIENCE_ROUNDED,
                on_click=lambda _, number=element.number: self._on_open_in_lab(number),
            )
            controls.append(self._open_in_lab_button)
        else:
            self._open_in_lab_button = None
        return ft.Column(
            controls=controls,
            spacing=12,
            expand=True,
        )


    def _empty_properties_content(self) -> ft.Column:
        return ft.Column(
            controls=[
                ft.Text(
                    "No matching elements",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                ),
                ft.Text(
                    "Change the search or category filter to see results.",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
            ],
            spacing=8,
        )

    def _matches(self, element: ElementInfo) -> bool:
        if (
            self._category_filter is not None
            and element.category != self._category_filter
        ):
            return False
        if not self._query:
            return True

        searchable_values = (
            str(element.number),
            element.symbol,
            element.name,
            element.weight,
            element.category,
            element.phase,
            str(element.group or ""),
            str(element.period),
            element.block,
        )
        return any(
            self._query in value.casefold()
            for value in searchable_values
        )

    def _refresh_filters(self) -> None:
        from time import perf_counter

        started = perf_counter()
        matching_numbers = {
            number
            for number, element in self._elements.items()
            if self._matches(element)
        }
        self._matching_numbers = matching_numbers

        if not matching_numbers:
            self._selected_number = None
            self._properties_panel.content = self._empty_properties_content()
        elif self._selected_number is None and not self._allow_empty_selection:
            self._selected_number = min(matching_numbers)
            self._properties_panel.content = self._properties_content(
                self._elements[self._selected_number]
            )
        elif self._selected_number not in matching_numbers:
            self._selected_number = None
            self._properties_panel.content = self._empty_properties_content()

        for number, cell in self._cells.items():
            is_match = number in matching_numbers
            is_selected = number == self._selected_number
            state = (1 if is_match else 0.18, is_selected, not is_match)
            if self._cell_filter_state.get(number) == state:
                continue
            cell.opacity = state[0]
            cell.scale = 1.025 if is_selected else 1
            cell.disabled = state[2]
            cell.border = ft.Border.all(
                2 if is_selected else 1,
                ft.Colors.BLUE if is_selected else "#52525B",
            )
            self._cell_filter_state[number] = state

        self._last_search_duration_ms = (perf_counter() - started) * 1000
        self.update()

    def _on_layout_size_change(
        self,
        event: ft.LayoutSizeChangeEvent[ft.LayoutControl],
    ) -> None:
        width = max(0, round(event.width, 1))
        if width == self._available_width:
            return
        self._available_width = width
        layout_changed = self._update_responsive_layout()
        resized = self._resize_table()
        if layout_changed or resized:
            self.update()

    def _update_responsive_layout(self) -> bool:
        side_by_side = (
            self._properties_expanded
            and self._available_width >= _SIDE_BY_SIDE_MIN_WIDTH
        )
        layout_state = (side_by_side, self._properties_expanded)
        if layout_state == self._layout_state:
            return False

        self._table_column.col = 9 if side_by_side else 12
        self._properties_column.col = 3 if side_by_side else 12
        self._properties_column.visible = self._properties_expanded
        self._layout_state = layout_state
        return True

    def _resize_table(self) -> bool:
        if self._available_width <= 0:
            return False

        side_by_side = self._layout_state[0]
        available_table_width = self._available_width * (
            0.75 if side_by_side else 1
        )
        if side_by_side:
            available_table_width -= 12

        cell_width = max(34, (available_table_width - 17 * 2) / 18)
        spacing = max(2, min(_CELL_SPACING, round(cell_width * 4 / _CELL_WIDTH)))
        cell_width = max(
            34,
            (available_table_width - 17 * spacing) / 18,
        )
        cell_width = round(cell_width, 1)
        cell_height = round(_CELL_HEIGHT * cell_width / _CELL_WIDTH)
        font_scale = cell_width / _CELL_WIDTH
        signature = (
            self._available_width,
            side_by_side,
            cell_width,
            cell_height,
            spacing,
            round(font_scale, 4),
        )
        if signature == self._resize_signature:
            return False
        self._resize_signature = signature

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

        for labels in self._cell_texts.values():
            number_text, symbol_text, name_text, weight_text = labels
            number_size = max(6, round(9 * font_scale))
            symbol_size = max(14, round(20 * font_scale))
            name_size = max(7, round(10 * font_scale))
            weight_size = max(6, round(8 * font_scale))
            if number_text.size != number_size:
                number_text.size = number_size
            if symbol_text.size != symbol_size:
                symbol_text.size = symbol_size
            if symbol_text.width != cell_width - 8:
                symbol_text.width = cell_width - 8
            if name_text.size != name_size:
                name_text.size = name_size
            if name_text.width != cell_width - 8:
                name_text.width = cell_width - 8
            if weight_text.size != weight_size:
                weight_text.size = weight_size
        for header_row in self._cell_header_rows:
            if header_row.width != cell_width - 8:
                header_row.width = cell_width - 8

        for row in self._table_rows:
            if row.spacing != spacing:
                row.spacing = spacing
        table_width = cell_width * 18 + spacing * 17
        table_height = 20 + cell_height * 9 + spacing * 9
        if self._table_content.width != table_width:
            self._table_content.width = table_width
        if self._table_content.height != table_height:
            self._table_content.height = table_height
        if self._table_content.spacing != spacing:
            self._table_content.spacing = spacing
        return True

    def toggle_properties(self) -> bool:
        self._properties_expanded = not self._properties_expanded
        self._update_responsive_layout()
        self._resize_signature = None
        self._resize_table()
        self.update()
        return self._properties_expanded

    def set_category(self, category: str | None) -> None:
        if category is not None and category not in CATEGORY_COLORS:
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
        self._selected_number = number
        self._properties_panel.content = self._properties_content(
            self._elements[number]
        )
        for cell_number in {previous_number, number} - {None}:
            cell = self._cells[cell_number]
            is_selected = cell_number == number
            cell.scale = 1.025 if is_selected else 1
            cell.border = ft.Border.all(
                2 if is_selected else 1,
                ft.Colors.BLUE if is_selected else ft.Colors.BLACK_12,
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
