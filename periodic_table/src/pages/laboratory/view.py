from math import isfinite

import flet as ft

from domain.elements import ELEMENTS_BY_NUMBER
from shared.element_categories import state_color
from laboratory.api import (
    ElementData,
    ReactantAmount,
    ReactionAPI,
    UnsupportedMixtureError,
)
from laboratory.reaction_catalog import KNOWN_REACTIONS
from laboratory.chemistry import (
    ReactionConditionObservation,
    SpeciesAmount,
    UnsupportedReactionError,
)

_CARD_BACKGROUND = ft.Colors.SURFACE
_CARD_BORDER = ft.Colors.OUTLINE_VARIANT
_BUTTON_BACKGROUND = ft.Colors.SURFACE_CONTAINER_HIGH
_BUTTON_BORDER = ft.Colors.OUTLINE_VARIANT
_ACCENT_COLOR = ft.Colors.PRIMARY
_REACTION_API = ReactionAPI(
    elements={
        number: ElementData(
            number=element.number,
            symbol=element.symbol,
            atomic_mass=float(element.weight.strip("()")),
        )
        for number, element in ELEMENTS_BY_NUMBER.items()
    },
    reactions=KNOWN_REACTIONS,
)


class Laboratory(
    ft.Container,
):
    def __init__(
        self,
        initial_element: int | None = None,
        initial_reaction_id: str | None = None,
        is_dark: bool = True,
    ):
        self._is_dark = is_dark
        self._phase_color_texts: list[tuple[ft.Text, str]] = []
        self._initial_reaction = next(
            (
                reaction
                for reaction in KNOWN_REACTIONS
                if reaction.id == initial_reaction_id
            ),
            None,
        )
        self._initial_reactant_amounts = (
            dict(self._initial_reaction.reactant_atom_counts)
            if self._initial_reaction is not None
            else {}
        )
        self._selected_element_numbers: list[int] = list(
            self._initial_reactant_amounts
        )
        if initial_element is not None:
            if initial_element not in ELEMENTS_BY_NUMBER:
                raise ValueError(f"Unknown element number: {initial_element}")
            if initial_element not in self._selected_element_numbers:
                self._selected_element_numbers.append(initial_element)
        self._pending_element_number: int | None = None
        self._amount_fields: dict[int, ft.TextField] = {}
        self._element_cards: dict[int, ft.Container] = {}
        self._pending_element_removals: set[int] = set()
        self._species_entries: dict[str, tuple[object, ft.TextField]] = {}
        self._species_cards: dict[str, ft.Container] = {}
        self._pending_species_removals: set[str] = {}
        self._element_search: ft.TextField
        self._element_suggestions: ft.Column
        self._add_element_button: ft.OutlinedButton
        self._run_reaction_button: ft.OutlinedButton
        self._clear_elements_button: ft.OutlinedButton
        self._selected_elements_row: ft.Row
        self._element_count = ft.Text("0 elements added")
        self._element_lab_status = ft.Text(
            "",
            color=ft.Colors.ON_SURFACE_VARIANT,
            visible=False,
        )
        if self._initial_reaction is not None:
            self._element_lab_status.value = (
                f"Loaded reactants from {self._initial_reaction.name}."
            )
            self._element_lab_status.visible = True
        self._reaction_result = ft.Container(
            content=ft.Container(),
            alignment=ft.Alignment.CENTER,
            visible=False,
        )
        self._available_card_width = 390
        self._compact_layout = False
        self._report_sections: list[ft.Container] = []
        self._species_details_column: ft.Column | None = None
        self._species_balance_panel: ft.Container | None = None
        super().__init__(
            content=self._home_content(),
            padding=24,
            expand=True,
            on_size_change=self._on_laboratory_size_change,
        )

    def apply_navigation_request(
        self,
        initial_element: int | None = None,
        initial_reaction_id: str | None = None,
    ) -> None:
        """Apply a one-time route handoff without recreating this page."""
        if initial_reaction_id is not None:
            reaction = next(
                (
                    item
                    for item in KNOWN_REACTIONS
                    if item.id == initial_reaction_id
                ),
                None,
            )
            if reaction is None:
                raise ValueError(f"Unknown reaction ID: {initial_reaction_id}")
            self._initial_reaction = reaction
            self._initial_reactant_amounts = dict(reaction.reactant_atom_counts)
            self._selected_element_numbers = list(
                self._initial_reactant_amounts
            )
            self._amount_fields.clear()
            self._element_cards.clear()
            self._element_lab_status.value = (
                f"Loaded reactants from {reaction.name}."
            )
            self._element_lab_status.visible = True

        if initial_element is not None:
            if initial_element not in ELEMENTS_BY_NUMBER:
                raise ValueError(f"Unknown element number: {initial_element}")
            if initial_element not in self._selected_element_numbers:
                self._selected_element_numbers.append(initial_element)

        self._pending_element_number = None
        self._element_search.value = ""
        self._element_suggestions.controls.clear()
        self._element_suggestions.visible = False
        self._add_element_button.disabled = True
        self._add_element_button.opacity = 0.5
        self._reaction_result.visible = False
        self._reaction_result.content = ft.Container()
        self._refresh_element_lab()

    def _on_laboratory_size_change(
        self,
        event: ft.LayoutSizeChangeEvent[ft.LayoutControl],
    ) -> None:
        available_width = max(180, round(event.width - 48 - 40))
        compact = available_width < 560
        if (
            available_width == self._available_card_width
            and compact == self._compact_layout
        ):
            return

        self._available_card_width = available_width
        self._compact_layout = compact

        def resize(control: ft.Control, width: float) -> None:
            if getattr(control, "width", None) != width:
                control.width = width

        search_width = min(420, available_width)
        resize(self._element_search, search_width)
        resize(self._element_suggestions, search_width)

        field_widths = (
            (self._species_formula_field, available_width if compact else 250),
            (self._species_amount_input, available_width if compact else 150),
            (self._species_phase_input, available_width if compact else 175),
            (self._condition_temperature_input, available_width if compact else 145),
            (self._condition_pressure_input, available_width if compact else 145),
            (self._condition_catalyst_input, available_width if compact else 145),
            (self._condition_solvent_input, available_width if compact else 145),
            (self._condition_environment_input, available_width if compact else 145),
            (self._condition_light_input, available_width if compact else 175),
        )
        for field, width in field_widths:
            resize(field, width)

        element_amount_width = 112 if compact else 170
        species_amount_width = 105 if compact else 125
        for field in self._amount_fields.values():
            resize(field, element_amount_width)
        for _, field in self._species_entries.values():
            resize(field, species_amount_width)

        for card in self._element_cards.values():
            resize(card, available_width)
        for card in self._species_cards.values():
            resize(card, available_width if compact else 320)

        resize(self._reaction_result, available_width)
        self._layout_species_result()
        section_width = self._report_section_width()
        for index, section in enumerate(self._report_sections):
            resize(section, section_width)
            section.height = (
                None if compact else getattr(self, "_report_section_height", None)
            )
            section.border = (
                None
                if compact or index == 0
                else ft.Border(left=ft.BorderSide(1, _CARD_BORDER))
            )

    def _home_content(self) -> ft.Column:
        return ft.Column(
            controls=[
                self._element_lab_card(),
            ],
            spacing=12,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )

    def _element_lab_card(self) -> ft.Container:
        self._element_search = ft.TextField(
            hint_text="Search by name, symbol, or atomic number",
            prefix_icon=ft.Icons.SEARCH,
            width=420,
            dense=True,
            on_change=lambda event: self._filter_element_suggestions(
                event.control.value or ""
            ),
            on_submit=lambda event: self._select_first_element_suggestion(),
        )
        self._element_suggestions = ft.Column(
            controls=[],
            spacing=2,
            visible=False,
            opacity=0,
            animate_opacity=ft.Animation(130, ft.AnimationCurve.EASE_OUT),
            width=420,
        )
        self._selected_elements_row = ft.Row(
            controls=[
                self._create_and_cache_element_card(number)
                for number in self._selected_element_numbers
            ],
            spacing=12,
            run_spacing=12,
            wrap=True,
        )
        self._update_element_count()
        self._add_element_button = ft.OutlinedButton(
            content="Add element",
            icon=ft.Icons.ADD,
            style=self._action_button_style(),
            disabled=True,
            opacity=0.5,
            on_click=lambda _: self._add_selected_element(),
        )
        self._run_reaction_button = ft.OutlinedButton(
            content="Run simulation",
            icon=ft.Icons.PLAY_ARROW,
            style=self._action_button_style(),
            disabled=len(self._selected_element_numbers) < 2,
            opacity=0.5 if len(self._selected_element_numbers) < 2 else 1,
            on_click=lambda _: self._run_reaction(),
        )
        self._clear_elements_button = ft.OutlinedButton(
            content="Clear elements",
            icon=ft.Icons.REPLAY,
            style=self._action_button_style(),
            disabled=not self._selected_element_numbers,
            opacity=0.5 if not self._selected_element_numbers else 1,
            on_click=lambda _: self._clear_selected_elements(),
        )

        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "Build a virtual reaction",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                    ),
                    ft.Text(
                        "Atom totals only; use species simulation for formula-aware matching.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Row(
                        controls=[
                            self._element_search,
                            self._add_element_button,
                        ],
                        spacing=8,
                        run_spacing=8,
                        wrap=True,
                    ),
                    self._element_suggestions,
                    self._element_count,
                    self._selected_elements_row,
                    ft.Row(
                        controls=[
                            self._run_reaction_button,
                            self._clear_elements_button,
                        ],
                        spacing=8,
                        wrap=True,
                    ),
                    self._element_lab_status,
                    self._reaction_result,
                    self._species_lab_card(),
                ],
                spacing=12,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=20,
            bgcolor=_CARD_BACKGROUND,
            border=ft.Border.all(1, _CARD_BORDER),
            border_radius=14,
            expand=True,
        )

    def _species_lab_card(self) -> ft.Container:
        self._species_formula_field = ft.TextField(
            label="Chemical formula",
            hint_text="H₂, O₂, H₂O, NaCl",
            width=250,
            dense=True,
        )
        self._species_amount_input = ft.TextField(
            label="Amount (mol)",
            value="1",
            width=150,
            dense=True,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        self._species_phase_input = ft.TextField(
            label="Phase (optional)",
            hint_text="gas / liquid / solid / aqueous",
            width=175,
            dense=True,
        )
        self._condition_temperature_input = ft.TextField(
            label="Temperature (K)",
            width=145,
            dense=True,
        )
        self._condition_pressure_input = ft.TextField(
            label="Pressure (Pa)",
            width=145,
            dense=True,
        )
        self._condition_catalyst_input = ft.TextField(
            label="Catalyst",
            width=145,
            dense=True,
        )
        self._condition_solvent_input = ft.TextField(
            label="Solvent",
            width=145,
            dense=True,
        )
        self._condition_environment_input = ft.TextField(
            label="Environment",
            width=145,
            dense=True,
        )
        self._condition_light_input = ft.TextField(
            label="Light present (true/false)",
            width=175,
            dense=True,
        )
        self._species_row = ft.Row(
            controls=[],
            spacing=12,
            run_spacing=12,
            wrap=True,
        )
        self._species_count = ft.Text("0 chemical species added")
        self._species_status = ft.Text(
            "",
            color=ft.Colors.ON_SURFACE_VARIANT,
            visible=False,
        )
        self._species_result = ft.Container(
            content=ft.Container(),
            visible=False,
            opacity=0,
            scale=0.985,
            animate_opacity=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
            padding=8,
        )
        self._add_species_button = ft.OutlinedButton(
            content="Add species",
            icon=ft.Icons.ADD,
            style=self._action_button_style(),
            on_click=lambda _: self._add_species(),
        )
        self._run_species_button = ft.OutlinedButton(
            content="Identify reaction",
            icon=ft.Icons.PLAY_ARROW,
            style=self._action_button_style(),
            disabled=True,
            opacity=0.5,
            on_click=lambda _: self._run_species_simulation(),
        )
        self._clear_species_button = ft.OutlinedButton(
            content="Clear species",
            icon=ft.Icons.REPLAY,
            style=self._action_button_style(),
            disabled=True,
            opacity=0.5,
            on_click=lambda _: self._clear_species(),
        )
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        "Chemical species simulation",
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                    ),
                    ft.Text(
                        "Formula-aware matching against registered reaction models.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Row(
                        controls=[
                            self._species_formula_field,
                            self._species_amount_input,
                            self._species_phase_input,
                            self._add_species_button,
                        ],
                        spacing=8,
                        run_spacing=8,
                        wrap=True,
                    ),
                    ft.Text(
                        "Optional observed reaction conditions (shared by both input modes)",
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.ON_SURFACE,
                    ),
                    ft.Row(
                        controls=[
                            self._condition_temperature_input,
                            self._condition_pressure_input,
                            self._condition_catalyst_input,
                        ],
                        spacing=8,
                        run_spacing=8,
                        wrap=True,
                    ),
                    ft.Row(
                        controls=[
                            self._condition_solvent_input,
                            self._condition_environment_input,
                            self._condition_light_input,
                        ],
                        spacing=8,
                        run_spacing=8,
                        wrap=True,
                    ),
                    self._species_count,
                    self._species_row,
                    ft.Row(
                        controls=[
                            self._run_species_button,
                            self._clear_species_button,
                        ],
                        spacing=8,
                        wrap=True,
                    ),
                    self._species_status,
                    self._species_result,
                ],
                spacing=10,
            ),
            padding=20,
            bgcolor=_CARD_BACKGROUND,
            border=ft.Border.all(1, _CARD_BORDER),
            border_radius=14,
        )

    def _read_condition_observation(self) -> ReactionConditionObservation:
        def optional_number(field: ft.TextField, label: str) -> float | None:
            raw = (field.value or "").strip()
            if not raw:
                return None
            try:
                value = float(raw)
            except ValueError as error:
                raise ValueError(f"{label} must be numeric.") from error
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{label} must be positive and finite.")
            return value

        light_text = (self._condition_light_input.value or "").strip().casefold()
        if light_text in ("", "unknown"):
            light_present = None
        elif light_text == "true":
            light_present = True
        elif light_text == "false":
            light_present = False
        else:
            raise ValueError("Light present must be true, false, or blank.")

        return ReactionConditionObservation(
            temperature_kelvin=optional_number(
                self._condition_temperature_input, "Temperature"
            ),
            pressure_pascal=optional_number(self._condition_pressure_input, "Pressure"),
            catalyst=(self._condition_catalyst_input.value or "").strip() or None,
            solvent=(self._condition_solvent_input.value or "").strip() or None,
            environment=(self._condition_environment_input.value or "").strip() or None,
            light_present=light_present,
        )

    def _add_species(self) -> None:
        formula = (self._species_formula_field.value or "").strip()
        try:
            phase = (self._species_phase_input.value or "").strip() or None
            species = _REACTION_API.species_from_formula(formula, phase=phase)
            amount = float(self._species_amount_input.value or "")
            if amount <= 0 or not __import__("math").isfinite(amount):
                raise ValueError("Species amounts must be positive finite mole values.")
        except (TypeError, ValueError) as error:
            self._species_status.value = str(error)
            self._species_status.color = ft.Colors.ERROR
            self._species_status.visible = True
            self.update()
            return

        existing = self._species_entries.get(species.identity)
        if existing is not None:
            amount_field = existing[1]
            amount_field.value = f"{float(amount_field.value or 0) + amount:.12g}"
        else:
            amount_field = ft.TextField(
                label="Amount (mol)",
                value=f"{amount:.12g}",
                width=105 if self._compact_layout else 125,
                dense=True,
                keyboard_type=ft.KeyboardType.NUMBER,
            )
            self._species_entries[species.identity] = (species, amount_field)

        self._species_formula_field.value = ""
        self._species_amount_input.value = "1"
        self._species_phase_input.value = ""
        self._species_status.value = (
            "Species added. Add another compatible species if the selected model requires one."
            if len(self._species_entries) < 2
            else "Species added. Review amounts before identifying the reaction."
        )
        self._species_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._species_status.visible = True
        self._refresh_species_lab()

    def _create_and_cache_species_card(self, identity: str) -> ft.Container:
        card = self._species_card(identity)
        if self.page is not None:
            card.opacity = 0
            card.scale = 0.985
        self._species_cards[identity] = card
        return card

    def _species_card(self, identity: str) -> ft.Container:
        species, amount_field = self._species_entries[identity]
        return ft.Container(
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            content=ft.Row(
                controls=[
                    ft.Text(
                        (
                            f"{species.formula} ({species.phase})"
                            if species.phase
                            else species.formula
                        ),
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.PRIMARY,
                    ),
                    amount_field,
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        tooltip=f"Remove {species.formula}",
                        on_click=lambda _, key=identity: self._remove_species(key),
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=self._available_card_width if self._compact_layout else 320,
            padding=10,
            bgcolor=_BUTTON_BACKGROUND,
            border=ft.Border.all(1, _BUTTON_BORDER),
            border_radius=10,
        )

    def _remove_species(self, identity: str) -> None:
        if identity not in self._species_entries or identity in self._pending_species_removals:
            return
        card = self._species_cards.get(identity)
        if card is not None and self.page is not None:
            self._pending_species_removals.add(identity)
            card.opacity = 0
            card.scale = 0.985
            card.update()
            self.page.run_task(self._finish_remove_species, identity)
            return
        self._species_entries.pop(identity, None)
        self._species_cards.pop(identity, None)
        self._refresh_species_lab()

    async def _finish_remove_species(self, identity: str) -> None:
        import asyncio

        await asyncio.sleep(0.15)
        self._pending_species_removals.discard(identity)
        self._species_entries.pop(identity, None)
        self._species_cards.pop(identity, None)
        self._refresh_species_lab()

    def _clear_species(self) -> None:
        self._pending_species_removals.clear()
        self._species_entries.clear()
        self._species_cards.clear()
        self._species_status.value = "Enter chemical formulas to begin."
        self._species_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._species_status.visible = True
        self._refresh_species_lab()

    def _refresh_species_lab(self) -> None:
        self._species_count.value = (
            f"{len(self._species_entries)} chemical species added"
        )
        self._species_row.controls = [
            (
                self._species_cards[identity]
                if identity in self._species_cards
                else self._create_and_cache_species_card(identity)
            )
            for identity in self._species_entries
        ]
        self._run_species_button.disabled = len(self._species_entries) < 1
        self._run_species_button.opacity = (
            0.5 if self._run_species_button.disabled else 1
        )
        self._clear_species_button.disabled = not self._species_entries
        self._clear_species_button.opacity = (
            0.5 if self._clear_species_button.disabled else 1
        )
        self._species_result.content = ft.Container()
        self._species_result.visible = False
        self.update()
        for card in self._species_row.controls:
            if isinstance(card, ft.Container):
                card.opacity = 1
                card.scale = 1
        self._species_row.update()

    def _run_species_simulation(self) -> None:
        try:
            amounts = [
                SpeciesAmount(
                    species=species,
                    moles=float(amount_field.value or ""),
                )
                for species, amount_field in self._species_entries.values()
            ]
            result = _REACTION_API.simulate_species(
                amounts,
                condition_observation=self._read_condition_observation(),
            )
        except UnsupportedReactionError as error:
            self._species_result.content = ft.Text(
                f"{error} No products have been inferred.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
            self._species_result.visible = True
            self._species_result.opacity = 0
            self._species_result.scale = 0.985
            self._species_status.value = "No supported reaction model was found."
            self._species_status.color = ft.Colors.ON_SURFACE_VARIANT
            self._species_status.visible = True
            self.update()
            return
        except (TypeError, ValueError) as error:
            self._species_status.value = str(error)
            self._species_status.color = ft.Colors.ERROR
            self._species_status.visible = True
            self.update()
            self._species_result.opacity = 1
            self._species_result.scale = 1
            self.update()
            return

        formula_by_identity = {
            species.identity: species.formula
            for species, amount_field in self._species_entries.values()
        }
        limiting = (
            ", ".join(
                formula_by_identity.get(identity, identity)
                for identity in result.limiting_reactants
            )
            or "None — conditions not satisfied"
        )
        details: list[ft.Control] = [
            ft.Text(
                result.reaction.name,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.ON_SURFACE,
            ),
            ft.Text(
                result.reaction.equation,
                size=18,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.PRIMARY,
            ),
            ft.Text(
                f"Classification: {result.reaction.reaction_type.value.replace('_', ' ').title()}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text(
                f"Model validation: {result.reaction.validation_status.title()}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text(
                f"Status: {result.support.value.replace('_', ' ').title()}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text(
                f"Limiting reactant(s): {limiting}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text("Theoretical products", weight=ft.FontWeight.W_600),
        ]
        for product in result.products:
            mass = (
                "mass unavailable"
                if product.mass_grams is None
                else f"{product.mass_grams:.4g} g"
            )
            details.append(
                ft.Text(
                    f"{product.species.formula}: {product.moles:.4g} mol ({mass})",
                    color=ft.Colors.ON_SURFACE,
                )
            )
        balance_panel = None
        if result.mass_balance_valid is not None:
            balance_color = (
                ft.Colors.PRIMARY if result.mass_balance_valid else ft.Colors.ERROR
            )
            balance_panel = ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(
                            "Material balance",
                            weight=ft.FontWeight.W_600,
                            color=balance_color,
                        ),
                        ft.Text(
                            f"Input: {result.input_mass_grams:.4g} g",
                            color=ft.Colors.ON_SURFACE,
                        ),
                        ft.Text(
                            f"Output: {result.output_mass_grams:.4g} g",
                            color=ft.Colors.ON_SURFACE,
                        ),
                        ft.Text(
                            f"Difference: {result.mass_balance_error_grams:.3g} g",
                            color=balance_color,
                        ),
                    ],
                    spacing=6,
                    tight=True,
                ),
                padding=ft.Padding.symmetric(vertical=8, horizontal=12),
                alignment=ft.Alignment.TOP_LEFT,
            )
        excess = [
            f"{formula_by_identity.get(identity, identity)}: {moles:.4g} mol"
            for identity, moles in result.excess_reactants.items()
            if moles > 1e-10
        ]
        if excess:
            details.append(
                ft.Text(
                    "Excess / remaining: " + "; ".join(excess),
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
        for warning in result.warnings:
            details.append(
                ft.Text(
                    f"Warning: {warning}",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
        self._species_details = ft.Column(
            controls=details,
            spacing=6,
            tight=True,
        )
        self._species_balance = balance_panel
        self._layout_species_result()
        self._species_result.visible = True
        self._species_result.opacity = 0
        self._species_result.scale = 0.985
        self._species_status.value = ""
        self._species_status.visible = False
        self.update()
        self._species_result.opacity = 1
        self._species_result.scale = 1
        self.update()

    def _layout_species_result(self) -> None:
        details = getattr(self, "_species_details", None)
        if details is None:
            return
        balance = getattr(self, "_species_balance", None)
        self._species_result.width = self._available_card_width
        if balance is None:
            details.expand = False
            details.width = self._available_card_width
            self._species_result.content = details
            return
        if self._compact_layout:
            details.expand = False
            details.width = None
            balance.border = None
            balance.width = None
            self._species_result.content = ft.Column(
                controls=[details, balance], spacing=12, tight=True,
            )
        else:
            details.width = None
            details.expand = True
            balance.border = ft.Border(left=ft.BorderSide(1, _CARD_BORDER))
            balance.width = 240
            self._species_result.content = ft.Row(
                controls=[details, balance],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.START,
                wrap=False,
            )

    def _track_phase_text(
        self,
        value: str,
        phase: str,
        size: int | None = None,
        width: int | None = None,
    ) -> ft.Text:
        control = ft.Text(
            value,
            size=size,
            width=width,
            weight=ft.FontWeight.BOLD,
            color=state_color(phase, self._is_dark),
        )
        self._phase_color_texts.append((control, phase))
        return control

    def apply_theme(self, is_dark: bool) -> None:
        if self._is_dark == is_dark:
            return
        self._is_dark = is_dark
        for control, phase in self._phase_color_texts:
            control.color = state_color(phase, is_dark)
        try:
            self.update()
        except RuntimeError:
            pass

    def _create_and_cache_element_card(self, number: int) -> ft.Container:
        # Route handoffs can create cards before this view is mounted.
        # Keep them visible by default instead of querying self.page here.
        card = self._selected_element_card(number)
        self._element_cards[number] = card
        return card

    def _selected_element_card(self, number: int) -> ft.Container:
        element = ELEMENTS_BY_NUMBER[number]
        amount_field = self._amount_fields.setdefault(
            number,
            ft.TextField(
                label="Amount (mol atoms)",
                value=str(self._initial_reactant_amounts.get(number, 1)),
                width=112 if self._compact_layout else 170,
                dense=True,
                keyboard_type=ft.KeyboardType.NUMBER,
            ),
        )
        return ft.Container(
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            content=ft.Row(
                controls=[
                    self._track_phase_text(element.symbol, element.phase, size=26),
                    ft.Column(
                        controls=[
                            ft.Text(
                                element.name,
                                weight=ft.FontWeight.W_600,
                                color=ft.Colors.ON_SURFACE,
                            ),
                            ft.Text(
                                f"Atomic number {element.number}",
                                size=12,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    amount_field,
                    ft.IconButton(
                        icon=ft.Icons.CLOSE,
                        tooltip=f"Remove {element.name}",
                        on_click=lambda _, selected=number: (
                            self._remove_selected_element(selected)
                        ),
                    ),
                ],
                spacing=8,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=self._available_card_width,
            padding=10,
            bgcolor=_BUTTON_BACKGROUND,
            border=ft.Border.all(1, _BUTTON_BORDER),
            border_radius=10,
        )

    def _add_selected_element(self) -> None:
        element_number = self._pending_element_number
        if element_number is None:
            self._element_lab_status.value = "Choose an element first."
            self._element_lab_status.color = ft.Colors.ERROR
            self._element_lab_status.visible = True
            self.update()
            return

        if element_number in self._selected_element_numbers:
            self._element_lab_status.value = (
                "Choose a different element; duplicates are not supported."
            )
            self._element_lab_status.color = ft.Colors.ERROR
            self._element_lab_status.visible = True
            self._pending_element_number = None
            self._add_element_button.disabled = True
            self._add_element_button.opacity = 0.5
            self.update()
            return
        self._selected_element_numbers.append(element_number)
        self._pending_element_number = None
        self._add_element_button.disabled = True
        self._add_element_button.opacity = 0.5
        self._element_lab_status.value = (
            "Add at least one more element before running the simulation."
            if len(self._selected_element_numbers) == 1
            else "Set the amount of each element, then run the simulation."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    def _filter_element_suggestions(self, query: str) -> None:
        self._pending_element_number = None
        self._add_element_button.disabled = True
        self._add_element_button.opacity = 0.5
        normalized = query.strip().casefold()
        matches = []
        if normalized:
            matches = [
                element
                for element in ELEMENTS_BY_NUMBER.values()
                if normalized in element.name.casefold()
                or normalized in element.symbol.casefold()
                or normalized == str(element.number)
            ][:8]

        self._element_suggestions.controls = [
            ft.Container(
                content=ft.TextButton(
                    content=ft.Row(
                        controls=[
                            self._track_phase_text(
                                element.symbol,
                                element.phase,
                                width=42,
                            ),
                            ft.Column(
                                controls=[
                                    ft.Text(
                                        element.name,
                                        weight=ft.FontWeight.W_600,
                                        color=ft.Colors.ON_SURFACE,
                                    ),
                                    ft.Text(
                                        f"Atomic number {element.number}",
                                        size=11,
                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                    ),
                                ],
                                spacing=0,
                                expand=True,
                            ),
                        ],
                        spacing=10,
                    ),
                    on_click=lambda _, number=element.number: (
                        self._select_element_suggestion(number)
                    ),
                ),
                padding=8,
                bgcolor=_BUTTON_BACKGROUND,
                border_radius=8,
            )
            for element in matches
        ]
        if normalized and not matches:
            self._element_suggestions.controls = [
                ft.Text(
                    "No matching elements found.",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            ]
        self._element_suggestions.visible = bool(normalized)
        self._element_suggestions.opacity = 1 if normalized else 0
        try:
            self._element_suggestions.update()
            self._add_element_button.update()
        except RuntimeError:
            pass

    def _select_first_element_suggestion(self) -> None:
        if self._element_suggestions.controls:
            first = self._element_suggestions.controls[0]
            if isinstance(first, ft.Container) and isinstance(
                first.content, ft.TextButton
            ):
                first.content.on_click(None)

    def _select_element_suggestion(self, number: int) -> None:
        if number not in ELEMENTS_BY_NUMBER:
            raise ValueError(f"Unknown element number: {number}")
        self._pending_element_number = number
        element = ELEMENTS_BY_NUMBER[number]
        self._element_search.value = f"{element.name} ({element.symbol})"
        self._element_suggestions.visible = False
        self._element_suggestions.controls.clear()
        self._add_element_button.disabled = False
        self._add_element_button.opacity = 1
        self._element_lab_status.value = (
            f"Selected {element.name} ({element.symbol}). Add it to the mixture."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        try:
            self._element_search.update()
            self._element_suggestions.update()
            self._add_element_button.update()
            self._element_lab_status.update()
        except RuntimeError:
            pass

    def _remove_selected_element(self, number: int) -> None:
        if number not in self._selected_element_numbers:
            raise ValueError(f"Element {number} is not in the laboratory.")
        if number in self._pending_element_removals:
            return
        card = self._element_cards.get(number)
        if card is not None and self.page is not None:
            self._pending_element_removals.add(number)
            card.opacity = 0
            card.scale = 0.985
            card.update()
            self.page.run_task(self._finish_remove_selected_element, number)
            return
        self._selected_element_numbers.remove(number)
        self._amount_fields.pop(number, None)
        self._element_cards.pop(number, None)
        self._element_lab_status.value = (
            "Add two or more elements. Amounts are measured in moles of atoms."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    async def _finish_remove_selected_element(self, number: int) -> None:
        import asyncio

        await asyncio.sleep(0.15)
        self._pending_element_removals.discard(number)
        if number not in self._selected_element_numbers:
            return
        self._selected_element_numbers.remove(number)
        self._amount_fields.pop(number, None)
        self._element_cards.pop(number, None)
        self._element_lab_status.value = (
            "Add two or more elements. Amounts are measured in moles of atoms."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    def _clear_selected_elements(self) -> None:
        self._pending_element_removals.clear()
        self._selected_element_numbers.clear()
        self._pending_element_number = None
        self._amount_fields.clear()
        self._element_cards.clear()
        self._element_lab_status.value = (
            "Add two or more elements. Amounts are measured in moles of atoms."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    def _refresh_element_lab(self) -> None:
        self._update_element_count()
        self._selected_elements_row.controls = [
            (
                self._element_cards[number]
                if number in self._element_cards
                else self._create_and_cache_element_card(number)
            )
            for number in self._selected_element_numbers
        ]
        self._add_element_button.disabled = self._pending_element_number is None
        self._add_element_button.opacity = (
            0.5 if self._add_element_button.disabled else 1
        )
        self._run_reaction_button.disabled = len(self._selected_element_numbers) < 2
        self._run_reaction_button.opacity = (
            0.5 if self._run_reaction_button.disabled else 1
        )
        self._clear_elements_button.disabled = not self._selected_element_numbers
        self._clear_elements_button.opacity = (
            0.5 if self._clear_elements_button.disabled else 1
        )
        self._reaction_result.visible = False
        self._reaction_result.content = ft.Container()
        self._element_lab_status.visible = True
        try:
            self.update()
            for card in self._selected_elements_row.controls:
                if isinstance(card, ft.Container):
                    card.opacity = 1
                    card.scale = 1
            self._selected_elements_row.update()
        except RuntimeError:
            pass

    def _update_element_count(self) -> None:
        count = len(self._selected_element_numbers)
        label = "element" if count == 1 else "elements"
        self._element_count.value = f"{count} {label} added"

    def _run_reaction(self) -> None:
        self._reaction_result.visible = False
        if len(self._selected_element_numbers) < 2:
            self._element_lab_status.value = (
                "Add at least two different elements before running a simulation."
            )
            self._element_lab_status.color = ft.Colors.ERROR
            self._element_lab_status.visible = True
            self.update()
            return

        try:
            mixture = [
                ReactantAmount(
                    element_number=number,
                    moles=float(self._amount_fields[number].value or ""),
                )
                for number in self._selected_element_numbers
            ]
            result = _REACTION_API.simulate_elements(
                mixture,
                condition_observation=self._read_condition_observation(),
            )
        except UnsupportedMixtureError as error:
            self._reaction_result.content = ft.Text(
                f"{error} The simulation does not predict an unregistered " "reaction.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
            self._reaction_result.visible = True
            self._element_lab_status.value = (
                "This mixture has no reaction model in the catalog."
            )
            self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
            self._element_lab_status.visible = True
            self.update()
            return
        except ValueError as error:
            self._element_lab_status.value = str(error)
            self._element_lab_status.color = ft.Colors.ERROR
            self._element_lab_status.visible = True
            self.update()
            return

        reaction = result.reaction

        input_items = [
            ft.Text(
                f"{ELEMENTS_BY_NUMBER[number].symbol}  "
                f"{float(self._amount_fields[number].value):.4g} mol atoms",
                color=ft.Colors.ON_SURFACE,
            )
            for number in self._selected_element_numbers
        ]
        products = [
            ft.Text(
                f"{product.species.formula}  ·  {product.moles:.4g} mol"
                + (
                    f"  ·  {product.mass_grams:.4g} g"
                    if product.mass_grams is not None
                    else ""
                ),
                weight=ft.FontWeight.W_600,
                color=ft.Colors.ON_SURFACE,
            )
            for product in result.products
        ]

        reactant_names = {
            item.species.identity: item.species.formula for item in reaction.reactants
        }
        limiting_names = (
            ", ".join(
                reactant_names.get(identity, identity)
                for identity in result.limiting_reactants
            )
            or "Not reported"
        )
        leftovers = [
            f"{reactant_names.get(identity, identity)}: {moles:.4g} mol"
            for identity, moles in result.excess_reactants.items()
            if moles > 1e-10
        ]
        section_width = self._report_section_width()

        analysis_items: list[ft.Control] = [
            ft.Text(f"Limiting reactant: {limiting_names}", color=ft.Colors.ON_SURFACE),
        ]
        if leftovers:
            analysis_items.append(
                ft.Text(
                    "Unreacted: " + "; ".join(leftovers), color=ft.Colors.ON_SURFACE
                )
            )
        if result.mass_balance_valid is not None:
            balance_color = (
                ft.Colors.PRIMARY if result.mass_balance_valid else ft.Colors.ERROR
            )
            analysis_items.extend(
                [
                    ft.Text(
                        "Mass balance",
                        weight=ft.FontWeight.W_600,
                        color=balance_color,
                    ),
                    ft.Text(
                        f"In {result.input_mass_grams:.4g} g · "
                        f"Out {result.output_mass_grams:.4g} g · "
                        f"Δ {result.mass_balance_error_grams:.3g} g",
                        color=balance_color,
                    ),
                ]
            )

        max_rows = (
            max(
                len(input_items) + 1,
                len(products) or 1,
                len(analysis_items),
            )
            + 1
        )

        self._report_section_height = max_rows * 28 + 8

        self._report_sections = [
            self._report_section(
                "Elemental quantities",
                [
                    ft.Text(
                        "Amounts of atoms, not molecular reactant amounts.",
                        size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    *input_items,
                ],
                width=section_width,
                height=self._report_section_height,
            ),
            self._report_section(
                "Theoretical products",
                products
                or [
                    ft.Text(
                        "No products reported.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    )
                ],
                width=section_width,
                height=self._report_section_height,
                divider=True,
            ),
            self._report_section(
                "Reaction analysis",
                analysis_items,
                width=section_width,
                height=self._report_section_height,
                divider=True,
            ),
        ]

        condition_items: list[ft.Control] = [
            ft.Text(
                f"Classification: {reaction.reaction_type.value.replace('_', ' ').title()}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text(
                f"Model validation: {reaction.validation_status.title()}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text(
                f"Condition status: {result.support.value.replace('_', ' ').title()}",
                color=ft.Colors.ON_SURFACE,
            ),
        ]
        if reaction.conditions.notes:
            condition_items.append(
                ft.Text(
                    reaction.conditions.notes,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
        if result.warnings:
            condition_items.extend(
                ft.Text(
                    f"• {warning}",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
                for warning in result.warnings
            )

        report_header = ft.Row(
            controls=[
                ft.Column(
                    controls=[
                        ft.Text(
                            "Reaction report",
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Text(
                            reaction.name,
                            size=18,
                            weight=ft.FontWeight.BOLD,
                            color=ft.Colors.ON_SURFACE,
                        ),
                    ],
                    spacing=2,
                    tight=True,
                ),
                ft.Container(
                    content=ft.Text(
                        reaction.equation,
                        size=20,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.PRIMARY,
                        text_align=ft.TextAlign.RIGHT,
                    ),
                    alignment=ft.Alignment.CENTER_LEFT,
                ),
            ],
            spacing=16,
            run_spacing=8,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        report_sections_row = ft.Row(
            controls=self._report_sections,
            spacing=12,
            run_spacing=12,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )
        conditions_section = ft.Column(
            controls=[
                ft.Text(
                    "Conditions and limitations",
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                ),
                *condition_items,
            ],
            spacing=8,
            tight=True,
        )
        self._reaction_result.content = ft.Column(
            controls=[
                report_header,
                ft.Container(height=1, bgcolor=_CARD_BORDER),
                report_sections_row,
                ft.Container(height=1, bgcolor=_CARD_BORDER),
                conditions_section,
            ],
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            opacity=0,
            scale=0.98,
            animate_opacity=ft.Animation(320, ft.AnimationCurve.EASE_IN_OUT),
            animate_scale=ft.Animation(320, ft.AnimationCurve.EASE_IN_OUT),
        )
        self._reaction_result.width = self._available_card_width
        self._reaction_result.alignment = ft.Alignment.TOP_LEFT
        self._reaction_result.padding = 16
        self._reaction_result.bgcolor = _BUTTON_BACKGROUND
        self._reaction_result.border = ft.Border.all(1, _BUTTON_BORDER)
        self._reaction_result.border_radius = 12
        self._reaction_result.visible = True
        self._element_lab_status.value = ""
        self._element_lab_status.visible = False
        self.update()
        result_view = self._reaction_result.content
        if isinstance(result_view, ft.Column):
            result_view.opacity = 1
            result_view.scale = 1
        self.update()

    def _report_section_width(self) -> float:
        content_width = max(180, self._available_card_width - 34)
        if self._compact_layout:
            return content_width
        return max(150, (content_width - 24) // 3 - 2)

    def _report_section(
        self,
        title: str,
        controls: list[ft.Control],
        width: float,
        height: float | None = None,
        divider: bool = False,
    ) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, weight=ft.FontWeight.BOLD, color=ft.Colors.ON_SURFACE),
                    *controls,
                ],
                spacing=8,
                tight=True,
            ),
            width=width,
            height=None if self._compact_layout else height,   # <-- esta línea
            alignment=ft.Alignment.TOP_LEFT,
            padding=ft.Padding.symmetric(vertical=8, horizontal=8),
            border=(
                ft.Border(left=ft.BorderSide(1, _CARD_BORDER))
                if divider and not self._compact_layout
                else None
            ),
        )

    def _action_button_style(self) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            bgcolor=_BUTTON_BACKGROUND,
            color=_ACCENT_COLOR,
            side=ft.BorderSide(1, ft.Colors.PRIMARY),
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        )
