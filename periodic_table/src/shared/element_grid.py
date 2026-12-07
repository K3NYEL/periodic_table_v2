from collections.abc import Callable

import flet as ft

from domain.elements import ELEMENTS_BY_NUMBER, ElementInfo, _PERIOD_LAYOUT
from shared.element_search import build_entry, score
from shared.panel_properties import PropertiesPanel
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
        self._properties_visibility_generation = 0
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
        self._properties_panel = PropertiesPanel(
            element=self._elements[initial_selection or 1],
            selected_number=initial_selection or 1,
            is_dark=self._is_dark,
            on_open_in_lab=self._on_open_in_lab,
            on_close=lambda: self.set_properties_expanded(False),
        )
        self._property_symbol = self._properties_panel._property_symbol
        self._property_name = self._properties_panel._property_name
        self._property_category = self._properties_panel._property_category
        self._property_identity_badge = self._properties_panel._property_identity_badge
        self._open_in_lab_button = self._properties_panel._open_in_lab_button
        self._property_value_texts = self._properties_panel._property_value_texts
        self._properties_scroll_content = self._properties_panel._properties_scroll_content
        self._properties_identity_header = self._properties_panel._properties_identity_header
        self._repeat_selection_warning = self._properties_panel._repeat_selection_warning
        self._close_properties_button = self._properties_panel._close_properties_button
        self._table_column = ft.Container(
            content=self._create_table(),
            col=8 if side_by_side else 12,
            expand=True,
            opacity=1,
            animate_opacity=ft.Animation(100, ft.AnimationCurve.EASE_OUT),
        )
        self._properties_status = ft.Text(
            "No matching elements",
            color=ft.Colors.ON_SURFACE_VARIANT,
            visible=False,
        )
        self._properties_column = ft.Container(
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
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
        self._properties_panel.apply_theme(is_dark)
        for number in self._cells:
            self._update_cell_border(number)
        self.update()

    def _update_cell_border(self, number: int) -> None:
        is_active = number == self._selected_number or number == self._hovered_number
        cell = self._cells[number]
        if is_active and cell.animate is None:
            cell.animate = ft.Animation(
                duration=140,
                curve=ft.AnimationCurve.EASE_OUT,
            )
        cell.border = ft.Border.all(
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
        self._table_column.opacity = 0.96
        try:
            self._table_column.update()
        except RuntimeError:
            pass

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
                self._properties_panel.set_element(self._elements[self._selected_number], self._selected_number)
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
        self._table_column.opacity = 1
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
        await self._properties_panel._hide_repeat_selection_warning(generation)

    @property
    def _warning_task_generation(self) -> int:
        return self._properties_panel._warning_task_generation

    def set_properties_expanded(self, expanded: bool) -> bool:
        if self._properties_expanded == expanded:
            return self._properties_expanded
        if not expanded:
            self._properties_panel.hide_repeat_selection_warning()
        self._properties_expanded = expanded
        self._properties_visibility_generation += 1
        generation = self._properties_visibility_generation
        if expanded:
            self._properties_column.visible = True
            self._properties_column.opacity = 0
            self._properties_column.scale = 0.985
        else:
            self._properties_column.opacity = 0
            self._properties_column.scale = 0.985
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
        if self.page is not None:
            if expanded:
                self.page.run_task(
                    self._show_properties_column_after_frame,
                    generation,
                )
            else:
                self.page.run_task(
                    self._hide_properties_column_after_animation,
                    generation,
                )
        elif expanded:
            self._properties_column.opacity = 1
            self._properties_column.scale = 1
        else:
            self._properties_column.visible = False
        return self._properties_expanded

    async def _show_properties_column_after_frame(self, generation: int) -> None:
        import asyncio

        await asyncio.sleep(0.03)
        if (
            generation == self._properties_visibility_generation
            and self._properties_expanded
        ):
            self._properties_column.opacity = 1
            self._properties_column.scale = 1
            self._properties_column.update()

    async def _hide_properties_column_after_animation(self, generation: int) -> None:
        import asyncio

        await asyncio.sleep(0.18)
        if (
            generation == self._properties_visibility_generation
            and not self._properties_expanded
        ):
            self._properties_column.visible = False
            self._properties_column.update()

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
        self._selected_number = number
        self._properties_panel.visible = True
        self._properties_status.visible = False
        self._properties_panel.set_element(self._elements[number], number)
        self._properties_panel.show_repeat_selection_warning(
            number == previous_number
        )
        if not self._properties_expanded:
            self.set_properties_expanded(True)
        for cell_number in {previous_number, number} - {None}:
            cell = self._cells[cell_number]
            if cell.animate is None:
                cell.animate = ft.Animation(
                    duration=140,
                    curve=ft.AnimationCurve.EASE_OUT,
                )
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

