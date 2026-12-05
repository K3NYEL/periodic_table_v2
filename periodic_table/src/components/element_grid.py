from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from components.element_categories import CATEGORY_COLORS, PHASE_COLORS


_ELEMENTS = (
    ("H", "Hydrogen", "1.008"),
    ("He", "Helium", "4.0026"),
    ("Li", "Lithium", "6.94"),
    ("Be", "Beryllium", "9.0122"),
    ("B", "Boron", "10.81"),
    ("C", "Carbon", "12.011"),
    ("N", "Nitrogen", "14.007"),
    ("O", "Oxygen", "15.999"),
    ("F", "Fluorine", "18.998"),
    ("Ne", "Neon", "20.180"),
    ("Na", "Sodium", "22.990"),
    ("Mg", "Magnesium", "24.305"),
    ("Al", "Aluminium", "26.982"),
    ("Si", "Silicon", "28.085"),
    ("P", "Phosphorus", "30.974"),
    ("S", "Sulfur", "32.06"),
    ("Cl", "Chlorine", "35.45"),
    ("Ar", "Argon", "39.948"),
    ("K", "Potassium", "39.098"),
    ("Ca", "Calcium", "40.078"),
    ("Sc", "Scandium", "44.956"),
    ("Ti", "Titanium", "47.867"),
    ("V", "Vanadium", "50.942"),
    ("Cr", "Chromium", "51.996"),
    ("Mn", "Manganese", "54.938"),
    ("Fe", "Iron", "55.845"),
    ("Co", "Cobalt", "58.933"),
    ("Ni", "Nickel", "58.693"),
    ("Cu", "Copper", "63.546"),
    ("Zn", "Zinc", "65.38"),
    ("Ga", "Gallium", "69.723"),
    ("Ge", "Germanium", "72.630"),
    ("As", "Arsenic", "74.922"),
    ("Se", "Selenium", "78.971"),
    ("Br", "Bromine", "79.904"),
    ("Kr", "Krypton", "83.798"),
    ("Rb", "Rubidium", "85.468"),
    ("Sr", "Strontium", "87.62"),
    ("Y", "Yttrium", "88.906"),
    ("Zr", "Zirconium", "91.224"),
    ("Nb", "Niobium", "92.906"),
    ("Mo", "Molybdenum", "95.95"),
    ("Tc", "Technetium", "(98)"),
    ("Ru", "Ruthenium", "101.07"),
    ("Rh", "Rhodium", "102.91"),
    ("Pd", "Palladium", "106.42"),
    ("Ag", "Silver", "107.87"),
    ("Cd", "Cadmium", "112.41"),
    ("In", "Indium", "114.82"),
    ("Sn", "Tin", "118.71"),
    ("Sb", "Antimony", "121.76"),
    ("Te", "Tellurium", "127.60"),
    ("I", "Iodine", "126.90"),
    ("Xe", "Xenon", "131.29"),
    ("Cs", "Caesium", "132.91"),
    ("Ba", "Barium", "137.33"),
    ("La", "Lanthanum", "138.91"),
    ("Ce", "Cerium", "140.12"),
    ("Pr", "Praseodymium", "140.91"),
    ("Nd", "Neodymium", "144.24"),
    ("Pm", "Promethium", "(145)"),
    ("Sm", "Samarium", "150.36"),
    ("Eu", "Europium", "151.96"),
    ("Gd", "Gadolinium", "157.25"),
    ("Tb", "Terbium", "158.93"),
    ("Dy", "Dysprosium", "162.50"),
    ("Ho", "Holmium", "164.93"),
    ("Er", "Erbium", "167.26"),
    ("Tm", "Thulium", "168.93"),
    ("Yb", "Ytterbium", "173.05"),
    ("Lu", "Lutetium", "174.97"),
    ("Hf", "Hafnium", "178.49"),
    ("Ta", "Tantalum", "180.95"),
    ("W", "Tungsten", "183.84"),
    ("Re", "Rhenium", "186.21"),
    ("Os", "Osmium", "190.23"),
    ("Ir", "Iridium", "192.22"),
    ("Pt", "Platinum", "195.08"),
    ("Au", "Gold", "196.97"),
    ("Hg", "Mercury", "200.59"),
    ("Tl", "Thallium", "204.38"),
    ("Pb", "Lead", "207.2"),
    ("Bi", "Bismuth", "208.98"),
    ("Po", "Polonium", "(209)"),
    ("At", "Astatine", "(210)"),
    ("Rn", "Radon", "(222)"),
    ("Fr", "Francium", "(223)"),
    ("Ra", "Radium", "(226)"),
    ("Ac", "Actinium", "(227)"),
    ("Th", "Thorium", "232.04"),
    ("Pa", "Protactinium", "231.04"),
    ("U", "Uranium", "238.03"),
    ("Np", "Neptunium", "(237)"),
    ("Pu", "Plutonium", "(244)"),
    ("Am", "Americium", "(243)"),
    ("Cm", "Curium", "(247)"),
    ("Bk", "Berkelium", "(247)"),
    ("Cf", "Californium", "(251)"),
    ("Es", "Einsteinium", "(252)"),
    ("Fm", "Fermium", "(257)"),
    ("Md", "Mendelevium", "(258)"),
    ("No", "Nobelium", "(259)"),
    ("Lr", "Lawrencium", "(266)"),
    ("Rf", "Rutherfordium", "(267)"),
    ("Db", "Dubnium", "(268)"),
    ("Sg", "Seaborgium", "(269)"),
    ("Bh", "Bohrium", "(270)"),
    ("Hs", "Hassium", "(277)"),
    ("Mt", "Meitnerium", "(278)"),
    ("Ds", "Darmstadtium", "(281)"),
    ("Rg", "Roentgenium", "(282)"),
    ("Cn", "Copernicium", "(285)"),
    ("Nh", "Nihonium", "(286)"),
    ("Fl", "Flerovium", "(289)"),
    ("Mc", "Moscovium", "(290)"),
    ("Lv", "Livermorium", "(293)"),
    ("Ts", "Tennessine", "(294)"),
    ("Og", "Oganesson", "(294)"),
)

_PERIOD_LAYOUT = (
    {1: 1, 18: 2},
    {1: 3, 2: 4, 13: 5, 14: 6, 15: 7, 16: 8, 17: 9, 18: 10},
    {1: 11, 2: 12, 13: 13, 14: 14, 15: 15, 16: 16, 17: 17, 18: 18},
    {
        1: 19, 2: 20, 3: 21, 4: 22, 5: 23, 6: 24, 7: 25, 8: 26, 9: 27,
        10: 28, 11: 29, 12: 30, 13: 31, 14: 32, 15: 33, 16: 34, 17: 35,
        18: 36,
    },
    {
        1: 37, 2: 38, 3: 39, 4: 40, 5: 41, 6: 42, 7: 43, 8: 44, 9: 45,
        10: 46, 11: 47, 12: 48, 13: 49, 14: 50, 15: 51, 16: 52, 17: 53,
        18: 54,
    },
    {
        1: 55, 2: 56, 3: -1, 4: 72, 5: 73, 6: 74, 7: 75, 8: 76, 9: 77,
        10: 78, 11: 79, 12: 80, 13: 81, 14: 82, 15: 83, 16: 84, 17: 85,
        18: 86,
    },
    {
        1: 87, 2: 88, 3: -2, 4: 104, 5: 105, 6: 106, 7: 107, 8: 108, 9: 109,
        10: 110, 11: 111, 12: 112, 13: 113, 14: 114, 15: 115, 16: 116,
        17: 117, 18: 118,
    },
    {group: number for group, number in zip(range(3, 18), range(57, 72))},
    {group: number for group, number in zip(range(3, 18), range(89, 104))},
)

_ALKALI_METALS = {3, 11, 19, 37, 55, 87}
_ALKALINE_EARTH_METALS = {4, 12, 20, 38, 56, 88}
_METALLOIDS = {5, 14, 32, 33, 51, 52, 84}
_POST_TRANSITION_METALS = {13, 31, 49, 50, 81, 82, 83, 113, 114, 115, 116}
_GASEOUS_ELEMENTS = {1, 2, 7, 8, 9, 10, 17, 18, 36, 54, 86}
_LIQUID_ELEMENTS = {35, 80}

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
        self._property_cards: list[ft.Container] = []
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
        self._property_cards = [
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(
                            label,
                            size=11,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Text(
                            value,
                            size=14,
                            weight=ft.FontWeight.W_600,
                            color=ft.Colors.ON_SURFACE,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                    spacing=4,
                    tight=True,
                ),
                width=self._property_card_width(),
                padding=10,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                border_radius=8,
            )
            for label, value in properties
        ]
        self._properties_grid = ft.Row(
            controls=self._property_cards,
            spacing=8,
            run_spacing=8,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.START,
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
            self._properties_grid,
        ]
        self._open_in_lab_button: ft.OutlinedButton | None = None
        if self._on_open_in_lab is not None:
            self._open_in_lab_button = ft.OutlinedButton(
                content="Open in Laboratory",
                icon=ft.Icons.SCIENCE_ROUNDED,
                on_click=lambda _, number=element.number: self._on_open_in_lab(number),
            )
            controls.append(self._open_in_lab_button)
        return ft.Column(
            controls=controls,
            spacing=12,
            expand=True,
        )

    def _property_card_width(self) -> float:
        if self._layout_state[0]:
            panel_width = self._available_width * 0.25 - 12
            return max(92, (panel_width - 32 - 8) / 2)

        content_width = max(0, self._available_width - 40 - 32)
        columns = 4 if content_width >= 760 else 3 if content_width >= 540 else 2
        return max(112, (content_width - 8 * (columns - 1)) / columns)

    def _resize_property_cards(self) -> bool:
        width = self._property_card_width()
        changed = False
        for card in self._property_cards:
            if card.width != width:
                card.width = width
                changed = True
        return changed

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
        properties_resized = self._resize_property_cards()
        if layout_changed or resized or properties_resized:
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
        self._resize_property_cards()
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
        self._resize_property_cards()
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
