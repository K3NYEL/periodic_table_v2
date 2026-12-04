import flet as ft

from components.element_grid import (
    ELEMENTS_BY_NUMBER,
    PHASE_COLORS,
)
from laboratory.api import (
    ElementData,
    ReactantAmount,
    Reaction,
    ReactionAPI,
    UnsupportedMixtureError,
)
from laboratory.reaction_catalog import KNOWN_REACTIONS
from laboratory.chemistry import SpeciesAmount, UnsupportedReactionError


_CARD_BACKGROUND = ft.Colors.SURFACE_CONTAINER_LOW
_CARD_BORDER = ft.Colors.OUTLINE_VARIANT
_BUTTON_BACKGROUND = ft.Colors.SURFACE_CONTAINER_HIGH
_BUTTON_BORDER = ft.Colors.OUTLINE_VARIANT
_ACCENT_COLOR = ft.Colors.PRIMARY
_SUPERSCRIPT_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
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


class Laboratory(ft.Container):
    def __init__(self):
        self._selected_element_numbers: list[int] = []
        self._amount_fields: dict[int, ft.TextField] = {}
        self._species_entries: dict[str, tuple[object, ft.TextField]] = {}
        self._element_picker: ft.Dropdown
        self._add_element_button: ft.OutlinedButton
        self._run_reaction_button: ft.OutlinedButton
        self._clear_elements_button: ft.OutlinedButton
        self._selected_elements_row: ft.Row
        self._element_count = ft.Text("0 elements added")
        self._element_lab_status = ft.Text(
            "Add two or more elements. Amounts are measured in moles of atoms.",
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        self._reaction_result = ft.Container(
            content=ft.Container(),
            alignment=ft.Alignment.CENTER,
            expand=True,
        )
        super().__init__(
            content=self._home_content(),
            padding=24,
            expand=True,
        )

    def _home_content(self) -> ft.Column:
        return ft.Column(
            controls=[
                ft.Text(
                    "Laboratory",
                    size=30,
                    weight=ft.FontWeight.BOLD,
                    color=ft.Colors.ON_SURFACE,
                    opacity=1,
                ),
                self._element_lab_card(),
            ],
            spacing=12,
            expand=True,
        )

    def _element_lab_card(self) -> ft.Container:
        self._element_picker = ft.Dropdown(
            label="Search the periodic table",
            hint_text="Choose an element by name, symbol, or number",
            options=[
                ft.DropdownOption(
                    key=str(element.number),
                    text=f"{element.symbol} - {element.name} "
                    f"({element.number})",
                )
                for element in ELEMENTS_BY_NUMBER.values()
            ],
            enable_filter=True,
            enable_search=True,
            width=420,
        )
        self._selected_elements_row = ft.Row(
            controls=[
                self._selected_element_card(number)
                for number in self._selected_element_numbers
            ],
            spacing=12,
            run_spacing=12,
            wrap=True,
        )
        self._element_count.value = (
            f"{len(self._selected_element_numbers)} elements added"
        )
        self._add_element_button = ft.OutlinedButton(
            content="Add element",
            icon=ft.Icons.ADD,
            style=self._action_button_style(),
            disabled=False,
            opacity=1,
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
                        f"{len(KNOWN_REACTIONS)} balanced reactions are "
                        "catalogued; other mixtures are not predicted.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Row(
                        controls=[
                            self._element_picker,
                            self._add_element_button,
                        ],
                        spacing=8,
                        run_spacing=8,
                        wrap=True,
                    ),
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
        self._species_row = ft.Row(
            controls=[],
            spacing=12,
            run_spacing=12,
            wrap=True,
        )
        self._species_count = ft.Text("0 chemical species added")
        self._species_status = ft.Text(
            "Enter chemical formulas. H, H₂, and H₂O are distinct species.",
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        self._species_result = ft.Container(
            content=ft.Container(),
            visible=False,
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
                        "Uses molecular and ionic formulas, not elemental atom totals. "
                        "Only registered, validated reaction models are considered.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    ),
                    ft.Row(
                        controls=[
                            self._species_formula_field,
                            self._species_amount_input,
                            self._add_species_button,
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

    def _add_species(self) -> None:
        formula = (self._species_formula_field.value or "").strip()
        try:
            species = _REACTION_API.species_from_formula(formula)
            amount = float(self._species_amount_input.value or "")
            if amount <= 0 or not __import__("math").isfinite(amount):
                raise ValueError("Species amounts must be positive finite mole values.")
        except (TypeError, ValueError) as error:
            self._species_status.value = str(error)
            self._species_status.color = "#F87171"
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
                width=125,
                dense=True,
                keyboard_type=ft.KeyboardType.NUMBER,
            )
            self._species_entries[species.identity] = (species, amount_field)

        self._species_formula_field.value = ""
        self._species_amount_input.value = "1"
        self._species_status.value = (
            "Species added. Add another supported reactant to identify a reaction."
            if len(self._species_entries) < 2
            else "Species added. Review amounts before identifying the reaction."
        )
        self._species_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._species_status.visible = True
        self._refresh_species_lab()

    def _species_card(self, identity: str) -> ft.Container:
        species, amount_field = self._species_entries[identity]
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(
                        species.formula,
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
            padding=10,
            bgcolor=_BUTTON_BACKGROUND,
            border=ft.Border.all(1, _BUTTON_BORDER),
            border_radius=10,
        )

    def _remove_species(self, identity: str) -> None:
        self._species_entries.pop(identity, None)
        self._refresh_species_lab()

    def _clear_species(self) -> None:
        self._species_entries.clear()
        self._species_status.value = "Enter chemical formulas to begin."
        self._species_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._species_status.visible = True
        self._refresh_species_lab()

    def _refresh_species_lab(self) -> None:
        self._species_count.value = (
            f"{len(self._species_entries)} chemical species added"
        )
        self._species_row.controls = [
            self._species_card(identity) for identity in self._species_entries
        ]
        self._run_species_button.disabled = len(self._species_entries) < 2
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

    def _run_species_simulation(self) -> None:
        try:
            amounts = [
                SpeciesAmount(
                    species=species,
                    moles=float(amount_field.value or ""),
                )
                for species, amount_field in self._species_entries.values()
            ]
            result = _REACTION_API.simulate_species(amounts)
        except UnsupportedReactionError as error:
            self._species_result.content = ft.Text(
                f"{error} No products have been inferred.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
            self._species_result.visible = True
            self._species_status.value = "No supported reaction model was found."
            self._species_status.color = ft.Colors.ON_SURFACE_VARIANT
            self._species_status.visible = True
            self.update()
            return
        except (TypeError, ValueError) as error:
            self._species_status.value = str(error)
            self._species_status.color = "#F87171"
            self._species_status.visible = True
            self.update()
            return

        formula_by_identity = {
            species.identity: species.formula
            for species, amount_field in self._species_entries.values()
        }
        limiting = ", ".join(
            formula_by_identity.get(identity, identity)
            for identity in result.limiting_reactants
        ) or "None — conditions not satisfied"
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
        self._species_result.content = ft.Column(controls=details, spacing=6)
        self._species_result.visible = True
        self._species_status.value = ""
        self._species_status.visible = False
        self.update()

    def _selected_element_card(self, number: int) -> ft.Container:
        element = ELEMENTS_BY_NUMBER[number]
        amount_field = self._amount_fields.setdefault(
            number,
            ft.TextField(
                label="Amount (mol atoms)",
                value="1",
                width=170,
                dense=True,
                keyboard_type=ft.KeyboardType.NUMBER,
            ),
        )
        return ft.Container(
            content=ft.Row(
                controls=[
                    ft.Text(
                        element.symbol,
                        size=26,
                        weight=ft.FontWeight.BOLD,
                        color=PHASE_COLORS[element.phase],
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
            width=390,
            padding=10,
            bgcolor=_BUTTON_BACKGROUND,
            border=ft.Border.all(1, _BUTTON_BORDER),
            border_radius=10,
        )

    def _add_selected_element(self) -> None:
        selection = self._element_picker.value
        if selection is None:
            self._element_lab_status.value = "Choose an element first."
            self._element_lab_status.color = "#F87171"
            self._element_lab_status.visible = True
            self.update()
            return

        element_number = next(
            (
                number
                for number in ELEMENTS_BY_NUMBER
                if str(number) == selection
            ),
            None,
        )
        if element_number is None:
            raise ValueError(f"Unknown element selection: {selection}")
        if element_number in self._selected_element_numbers:
            self._element_lab_status.value = (
                "Choose a different element; duplicates are not supported."
            )
            self._element_lab_status.color = "#F87171"
            self._element_lab_status.visible = True
            self.update()
            return
        self._selected_element_numbers.append(element_number)
        self._element_picker.value = None
        self._element_lab_status.value = (
            "Add at least one more element before running the simulation."
            if len(self._selected_element_numbers) == 1
            else "Set the amount of each element, then run the simulation."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    def _remove_selected_element(self, number: int) -> None:
        if number not in self._selected_element_numbers:
            raise ValueError(f"Element {number} is not in the laboratory.")
        self._selected_element_numbers.remove(number)
        self._amount_fields.pop(number, None)
        self._element_lab_status.value = (
            "Add two or more elements. Amounts are measured in moles of atoms."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    def _clear_selected_elements(self) -> None:
        self._selected_element_numbers.clear()
        self._amount_fields.clear()
        self._element_lab_status.value = (
            "Add two or more elements. Amounts are measured in moles of atoms."
        )
        self._element_lab_status.color = ft.Colors.ON_SURFACE_VARIANT
        self._element_lab_status.visible = True
        self._refresh_element_lab()

    def _refresh_element_lab(self) -> None:
        self._element_count.value = (
            f"{len(self._selected_element_numbers)} elements added"
        )
        self._selected_elements_row.controls = [
            self._selected_element_card(number)
            for number in self._selected_element_numbers
        ]
        self._add_element_button.disabled = False
        self._add_element_button.opacity = 1
        self._run_reaction_button.disabled = len(self._selected_element_numbers) < 2
        self._run_reaction_button.opacity = (
            0.5 if self._run_reaction_button.disabled else 1
        )
        self._clear_elements_button.disabled = (
            not self._selected_element_numbers
        )
        self._clear_elements_button.opacity = (
            0.5 if self._clear_elements_button.disabled else 1
        )
        self._reaction_result.visible = True
        self._reaction_result.content = ft.Container()
        self._element_lab_status.visible = True
        self.update()

    def _run_reaction(self) -> None:
        if len(self._selected_element_numbers) < 2:
            self._element_lab_status.value = (
                "Add at least two different elements before running a simulation."
            )
            self._element_lab_status.color = "#F87171"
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
            result = _REACTION_API.simulate(_REACTION_API.mix(mixture))
        except UnsupportedMixtureError as error:
            self._reaction_result.content = ft.Text(
                f"{error} The simulation does not predict an unregistered "
                "reaction.",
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
            self._element_lab_status.color = "#F87171"
            self._element_lab_status.visible = True
            self.update()
            return

        reaction = result.reaction
        diagram, electron_moves = self._electron_diagram(reaction)
        if reaction.electron_mode == "sharing":
            electron_summary = (
                f"Shared electron pairs: {reaction.electron_count}."
            )
        else:
            source_number, target_number = self._electron_transfer_endpoints(
                reaction
            )
            source = ELEMENTS_BY_NUMBER[source_number]
            target = ELEMENTS_BY_NUMBER[target_number]
            electron_summary = (
                f"Electron transfer per formula unit: "
                f"{reaction.electron_count} e⁻ "
                f"({source.name} → {target.name})."
            )
        products = [
            ft.Text(
                f"{product.formula}: {product.moles:.4g} mol "
                f"({product.mass_grams:.4g} g)",
                weight=ft.FontWeight.W_600,
                color=ft.Colors.ON_SURFACE,
            )
            for product in result.products
        ]
        limiting_names = ", ".join(
            ELEMENTS_BY_NUMBER[number].name
            for number in result.limiting_reactants
        )
        leftovers = [
            f"{ELEMENTS_BY_NUMBER[number].symbol}: {moles:.4g} mol atoms"
            for number, moles in result.remaining_reactants.items()
            if moles > 1e-10
        ]
        reaction_details: list[ft.Control] = [
            ft.Text(
                reaction.equation,
                size=18,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.PRIMARY,
            ),
            *products,
            ft.Text(
                f"Limiting reactant: {limiting_names}",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Text(
                electron_summary,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ]
        if leftovers:
            reaction_details.append(
                ft.Text(
                    "Unreacted: " + "; ".join(leftovers),
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )
        if reaction.conditions:
            reaction_details.append(
                ft.Text(
                    f"Conditions: {reaction.conditions}",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                )
            )

        self._reaction_result.content = ft.Row(
            controls=[
                diagram,
                ft.Column(
                    controls=reaction_details,
                    spacing=6,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            spacing=16,
            run_spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            wrap=True,
            opacity=0,
            scale=0.98,
            animate_opacity=ft.Animation(
                320,
                ft.AnimationCurve.EASE_IN_OUT,
            ),
            animate_scale=ft.Animation(
                320,
                ft.AnimationCurve.EASE_IN_OUT,
            ),
        )
        self._reaction_result.visible = True
        self._reaction_result.padding = 8
        self._element_lab_status.value = ""
        self._element_lab_status.visible = False
        self.update()
        for dot, left, top in electron_moves:
            dot.left = left
            dot.top = top
        result_view = self._reaction_result.content
        if isinstance(result_view, ft.Row):
            result_view.opacity = 1
            result_view.scale = 1
        self.update()

    @staticmethod
    def _electron_transfer_endpoints(
        reaction: Reaction,
    ) -> tuple[int, int]:
        if (
            reaction.electron_source is None
            or reaction.electron_target is None
        ):
            raise ValueError(
                "Electron-transfer reactions must specify source and target."
            )
        return reaction.electron_source, reaction.electron_target

    def _electron_diagram(
        self,
        reaction: Reaction,
    ) -> tuple[ft.Stack, list[tuple[ft.Container, float, float]]]:
        transfer_endpoints = (
            self._electron_transfer_endpoints(reaction)
            if reaction.electron_mode == "transfer"
            else None
        )
        atom_lefts = {
            self._selected_element_numbers[0]: 8,
            self._selected_element_numbers[1]: 206,
        }
        atoms: list[ft.Container] = []
        for number in self._selected_element_numbers:
            element = ELEMENTS_BY_NUMBER[number]
            symbol = element.symbol
            if transfer_endpoints is not None:
                source_number, target_number = transfer_endpoints
                if number == source_number:
                    charge = reaction.source_charge
                elif number == target_number:
                    charge = reaction.target_charge
                else:
                    charge = None
                if charge is not None:
                    charge_magnitude = (
                        ""
                        if abs(charge) == 1
                        else str(abs(charge)).translate(_SUPERSCRIPT_DIGITS)
                    )
                    symbol += f"{charge_magnitude}{'⁺' if charge > 0 else '⁻'}"
            atoms.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Text(
                                symbol,
                                size=22,
                                weight=ft.FontWeight.BOLD,
                                color=PHASE_COLORS[element.phase],
                                text_align=ft.TextAlign.CENTER,
                            ),
                            ft.Text(
                                element.name,
                                size=10,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                text_align=ft.TextAlign.CENTER,
                            ),
                        ],
                        spacing=2,
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    left=atom_lefts[number],
                    top=18,
                    width=84,
                    height=84,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=_BUTTON_BACKGROUND,
                    border=ft.Border.all(1, _BUTTON_BORDER),
                    border_radius=42,
                )
            )

        dots: list[ft.Container] = []
        moves: list[tuple[ft.Container, float, float]] = []
        dot_count = (
            reaction.electron_count
            if transfer_endpoints is not None
            else reaction.electron_count * 2
        )
        for index in range(dot_count):
            top = 45 + (
                index * 14
                if transfer_endpoints is not None
                else (index // 2) * 14
            )
            if transfer_endpoints is not None:
                source_number, target_number = transfer_endpoints
                donor_left = atom_lefts[source_number]
                target_left = atom_lefts[target_number]
                moving_right = target_left > donor_left
                start_left = donor_left + (76 if moving_right else 4)
                end_left = target_left + (4 if moving_right else 76)
                end_top = top
            else:
                starts_from_left = index % 2 == 0
                start_left = 92 if starts_from_left else 194
                end_left = 145 + (index % 2) * 12
                end_top = 45 + (index // 2) * 14

            dot = ft.Container(
                left=start_left,
                top=top,
                width=10,
                height=10,
                bgcolor=ft.Colors.PRIMARY,
                border_radius=5,
                animate_position=ft.Animation(
                    700,
                    ft.AnimationCurve.EASE_IN_OUT,
                ),
            )
            dots.append(dot)
            moves.append((dot, end_left, end_top))

        return (
            ft.Stack(
                controls=[*atoms, *dots],
                width=300,
                height=120,
            ),
            moves,
        )

    def _action_button_style(self) -> ft.ButtonStyle:
        return ft.ButtonStyle(
            bgcolor=_BUTTON_BACKGROUND,
            color=_ACCENT_COLOR,
            side=ft.BorderSide(1, "#3B82F6"),
            shape=ft.RoundedRectangleBorder(radius=10),
            padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        )