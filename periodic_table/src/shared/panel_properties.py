import asyncio
from collections.abc import Callable

import flet as ft

from domain.elements import ElementInfo
from shared.element_categories import category_color, state_color


class PropertiesPanel(ft.Container):
    def __init__(
        self,
        element: ElementInfo,
        selected_number: int,
        is_dark: bool = True,
        on_open_in_lab: Callable[[int], None] | None = None,
        on_close: Callable[[], None] | None = None,
    ):
        self._is_dark = is_dark
        self._selected_number = selected_number
        self._on_open_in_lab = on_open_in_lab
        self._on_close = on_close
        self._warning_task_generation = 0
        self._identity_animation_generation = 0
        content = self._properties_content(element)
        super().__init__(
            content=content,
            height=560,
            padding=16,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=12,
        )

    def set_element(self, element: ElementInfo, number: int) -> None:
        self._selected_number = number
        self._current_element = element
        self._update_properties_content(element)
        self._repeat_selection_warning.visible = False
        self._warning_task_generation += 1
        self._identity_animation_generation += 1
        generation = self._identity_animation_generation
        self._property_identity_badge.scale = 0.96
        if self.page is not None:
            self.page.run_task(self._restore_identity_badge_scale, generation)
        else:
            self._property_identity_badge.scale = 1

    async def _restore_identity_badge_scale(self, generation: int) -> None:
        await asyncio.sleep(0.035)
        if generation == self._identity_animation_generation:
            self._property_identity_badge.scale = 1
            self._property_identity_badge.update()

    def apply_theme(self, is_dark: bool) -> None:
        self._is_dark = is_dark
        element = self._current_element
        self._property_symbol.color = state_color(element.phase, is_dark)
        self._property_identity_badge.bgcolor = category_color(element.category, is_dark)
        self.update()

    def show_repeat_selection_warning(self, repeated: bool) -> None:
        self._warning_task_generation += 1
        self._repeat_selection_warning.visible = repeated
        if repeated and self.page is not None:
            self.page.run_task(
                self._hide_repeat_selection_warning,
                self._warning_task_generation,
            )

    async def _hide_repeat_selection_warning(self, generation: int) -> None:
        await asyncio.sleep(10)
        if (
            generation == self._warning_task_generation
            and self._repeat_selection_warning.visible
        ):
            self._repeat_selection_warning.visible = False
            self.update()

    def hide_repeat_selection_warning(self) -> None:
        self._warning_task_generation += 1
        self._repeat_selection_warning.visible = False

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
        self._current_element = element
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
            scale=1,
            animate_scale=ft.Animation(
                duration=150,
                curve=ft.AnimationCurve.EASE_OUT,
            ),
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
                    on_click=lambda _: self._on_close() if self._on_close is not None else None,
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


