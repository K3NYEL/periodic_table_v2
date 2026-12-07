"""Reference catalog page (the existing /chart route)."""

import asyncio
import json
from math import pi
from collections.abc import Callable
from dataclasses import dataclass

import flet as ft

from domain.elements import ELEMENTS_BY_NUMBER
from laboratory.reaction_catalog import KNOWN_REACTIONS
from laboratory.reaction_images import (
    get_reaction_product_image,
    product_display_name,
)
from laboratory.reference_catalogs import (
    delete_catalog,
    export_catalog_data,
    import_catalog_data,
    load_catalogs,
    save_catalog,
)

_CARD_BACKGROUND = ft.Colors.SURFACE
_CARD_BORDER = ft.Colors.OUTLINE_VARIANT

_CARD_HEIGHT = 260
_FLIP_HALF_MS = 260
_FLIP_FRAME_MS = 16


def _reaction_transform(angle: float) -> ft.Transform:
    matrix = ft.Matrix4.identity().set_entry(3, 2, 0.0015).rotate_y(angle)
    return ft.Transform(
        matrix=matrix,
        alignment=ft.Alignment.CENTER,
        filter_quality=ft.FilterQuality.MEDIUM,
    )


def _reaction_face_transform(flipped: bool) -> ft.Transform:
    matrix = ft.Matrix4.identity().rotate_y(pi if flipped else 0)
    return ft.Transform(
        matrix=matrix,
        alignment=ft.Alignment.CENTER,
        filter_quality=ft.FilterQuality.MEDIUM,
    )


@dataclass
class _ReactionCardState:
    reaction: object
    wrapper: ft.Container
    card: ft.Container
    front: ft.Control
    back: ft.Control | None = None
    flipped: bool = False
    busy: bool = False
    angle: float = 0.0


def _detail_label(value: str) -> ft.Text:
    return ft.Text(
        value,
        size=12,
        weight=ft.FontWeight.W_600,
        color=ft.Colors.ON_SURFACE_VARIANT,
    )


def _detail_chips(values: list[str]) -> ft.Row:
    return ft.Row(
        controls=[
            ft.Container(
                content=ft.Text(value, size=13),
                padding=ft.Padding.symmetric(horizontal=8, vertical=4),
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                border=ft.Border.all(1, _CARD_BORDER),
                border_radius=8,
            )
            for value in values
        ],
        wrap=True,
        spacing=6,
        run_spacing=6,
    )


class Chart(ft.Container):
    """Browse integrated educational models and manage reference-only catalogs."""

    def __init__(
        self,
        page: ft.Page | None = None,
        on_open_in_lab: Callable[[str], None] | None = None,
    ):
        self._page = page
        self._on_open_in_lab = on_open_in_lab
        self._available_width = 0
        self._reaction_states: dict[str, _ReactionCardState] = {}
        self._flipped_reaction_id: str | None = None
        self._hovered_reaction_ids: set[str] = set()
        self._reaction_cards: list[ft.Container] = []
        self._catalog_entry_rows: list[ft.Row] = []
        self._file_picker: ft.FilePicker | None = None
        self._export_slug: str | None = None
        if page is not None:
            self._file_picker = ft.FilePicker(on_result=self._on_file_picker_result)
            page.services.append(self._file_picker)
        self._catalogs = load_catalogs()
        self._catalog_list = ft.Column(spacing=10)
        self._import_json = ft.TextField(
            label="Catalog JSON",
            hint_text='Paste a JSON catalog with "name" and "entries".',
            multiline=True,
            min_lines=5,
            max_lines=10,
            expand=True,
        )
        self._export_json = ft.TextField(
            label="Exported JSON",
            multiline=True,
            min_lines=5,
            max_lines=10,
            read_only=True,
            expand=True,
            visible=False,
        )
        self._status = ft.Text(
            "Imported catalogs are reference-only and are not used by the simulator.",
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        self._pending_delete: str | None = None
        self._search = ft.TextField(
            label="Search catalog",
            hint_text="Search by reaction name or equation",
            prefix_icon=ft.Icons.SEARCH,
            dense=True,
            on_change=lambda event: self._refresh_integrated_catalog(
                event.control.value or ""
            ),
        )
        self._integrated_list = ft.ResponsiveRow(
            spacing=12,
            run_spacing=12,
            opacity=1,
            scale=1,
            animate_opacity=ft.Animation(140, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(140, ft.AnimationCurve.EASE_OUT),
        )
        self._refresh_catalog_list()
        self._refresh_integrated_catalog("")
        super().__init__(
            content=self._build_content(),
            expand=True,
            padding=0,
            margin=0,
            on_size_change=self._on_chart_size_change,
        )

    def _build_content(self) -> ft.Column:
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Column(
                        controls=[
                            self._integrated_card(),
                            self._user_catalog_card(),
                        ],
                        spacing=16,
                        scroll=ft.ScrollMode.AUTO,
                        expand=True,
                    ),
                    padding=20,
                    expand=True,
                ),
            ],
            spacing=0,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _card(self, title: str, controls: list[ft.Control]) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=20, weight=ft.FontWeight.BOLD),
                    *controls,
                ],
                spacing=12,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=20,
            bgcolor=_CARD_BACKGROUND,
            border=ft.Border.all(1, _CARD_BORDER),
            border_radius=14,
        )

    def _integrated_card(self) -> ft.Container:
        return self._card(
            "Integrated models",
            [self._search, self._integrated_list],
        )

    def _user_catalog_card(self) -> ft.Container:
        return self._card(
            "My reference catalogs",
            [
                self._catalog_list,
                ft.Divider(height=1),
                *self._file_import_controls(),
                self._import_json,
                ft.Row(
                    controls=[
                        ft.OutlinedButton(
                            content="Import JSON",
                            icon=ft.Icons.UPLOAD_FILE,
                            on_click=lambda _: self._import_catalog(),
                        ),
                        ft.OutlinedButton(
                            content="Clear input",
                            icon=ft.Icons.CLEAR,
                            on_click=lambda _: self._clear_import(),
                        ),
                    ],
                    wrap=True,
                    spacing=8,
                ),
                self._export_json,
                *self._file_export_controls(),
                self._status,
            ],
        )

    def _file_import_controls(self) -> list[ft.Control]:
        if self._file_picker is None:
            return []
        return [
            ft.OutlinedButton(
                content="Choose JSON file",
                icon=ft.Icons.UPLOAD_FILE,
                action=ft.PickFiles(
                    self._file_picker,
                    allow_multiple=False,
                    with_data=True,
                    file_type=ft.FilePickerFileType.CUSTOM,
                    allowed_extensions=["json"],
                ),
            )
        ]

    def _file_export_controls(self) -> list[ft.Control]:
        if self._file_picker is None:
            return []
        return [
            ft.OutlinedButton(
                content="Save export as .json",
                icon=ft.Icons.DOWNLOAD,
                on_click=self._save_export_file,
            )
        ]

    def _on_file_picker_result(self, event: ft.FilePickerResultEvent) -> None:
        if not event.files:
            self._status.value = "No file selected."
            self.update()
            return
        selected = event.files[0]
        if selected.size > 256_000:
            self._status.value = "Import failed: catalog exceeds the 256,000-byte limit."
            self._status.color = ft.Colors.ERROR
            self.update()
            return
        try:
            if selected.bytes is None:
                raise ValueError("The selected file could not be read.")
            data = json.loads(selected.bytes.decode("utf-8"))
            catalog = import_catalog_data(data)
        except (UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            self._status.value = f"Import failed: {error}"
            self._status.color = ft.Colors.ERROR
            self.update()
            return
        self._catalogs = load_catalogs()
        self._refresh_catalog_list()
        self._status.value = f"Imported {catalog.name}. Entries remain reference-only."
        self._status.color = ft.Colors.ON_SURFACE_VARIANT
        self.update()

    async def _save_export_file(self, _event) -> None:
        if self._file_picker is None or self._export_slug is None:
            self._status.value = "Choose Export JSON before saving a file."
            self.update()
            return
        try:
            payload = export_catalog_data(self._export_slug).encode("utf-8")
            await self._file_picker.save_file(
                file_name=f"{self._export_slug}.json",
                file_type=ft.FilePickerFileType.CUSTOM,
                allowed_extensions=["json"],
                src_bytes=payload,
            )
            self._status.value = "JSON export prepared."
            self._status.color = ft.Colors.ON_SURFACE_VARIANT
        except (OSError, ValueError, json.JSONDecodeError) as error:
            self._status.value = f"Export failed: {error}"
            self._status.color = ft.Colors.ERROR
        self.update()

    def _on_chart_size_change(self, event: ft.LayoutSizeChangeEvent) -> None:
        width = max(180, round(event.width - 40))
        if abs(width - self._available_width) < 2:
            return
        self._available_width = width
        if not self._catalog_entry_rows:
            return

        card_width = self._reaction_card_width()
        for row in self._catalog_entry_rows:
            row_changed = False
            for card in row.controls:
                if isinstance(card, ft.Container) and card.width != card_width:
                    card.width = card_width
                    row_changed = True
            if row_changed:
                row.update()

    def _reaction_card_width(self) -> float:
        width = self._available_width or 652
        columns = max(1, (width + 12 + 351) // 352)
        return max(180, (width - 12 * (columns - 1)) / columns)

    def _reaction_card(self, reaction) -> ft.Container:
        reactants = [
            f"{ELEMENTS_BY_NUMBER[number].symbol} · {count}"
            for number, count in sorted(reaction.reactant_atom_counts.items())
            if number in ELEMENTS_BY_NUMBER
        ]
        products = [product.formula for product in reaction.products]
        electron_label = (
            "Electron transfer"
            if reaction.electron_mode == "transfer"
            else "Electron sharing"
        )
        front = ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text(
                            reaction.name,
                            size=15,
                            weight=ft.FontWeight.W_600,
                            color=ft.Colors.ON_SURFACE,
                            max_lines=2,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Text(
                                "INTEGRATED",
                                size=9,
                                weight=ft.FontWeight.W_600,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                            padding=ft.Padding.symmetric(horizontal=7, vertical=4),
                            border=ft.Border.all(1, _CARD_BORDER),
                            border_radius=20,
                        ),
                    ],
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.START,
                ),
                ft.Container(
                    content=ft.Text(
                        reaction.equation,
                        size=16,
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.PRIMARY,
                        text_align=ft.TextAlign.CENTER,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    alignment=ft.Alignment.CENTER,
                    padding=ft.Padding.symmetric(vertical=8, horizontal=4),
                    border=ft.Border.only(
                        top=ft.BorderSide(1, _CARD_BORDER),
                        bottom=ft.BorderSide(1, _CARD_BORDER),
                    ),
                ),
                ft.Column(
                    controls=[
                        _detail_label("ELEMENTS INVOLVED"),
                        _detail_chips(reactants),
                    ],
                    spacing=5,
                    tight=True,
                ),
                ft.Column(
                    controls=[
                        _detail_label("PRODUCTS"),
                        _detail_chips(products),
                    ],
                    spacing=5,
                    tight=True,
                ),
                ft.Row(
                    controls=[
                        ft.Icon(
                            ft.Icons.SWAP_HORIZ if reaction.electron_mode == "transfer"
                            else ft.Icons.SHARE,
                            size=15,
                            color=ft.Colors.PRIMARY,
                        ),
                        ft.Text(
                            electron_label,
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                            expand=True,
                        ),
                        ft.Text(
                            "View details",
                            size=11,
                            color=ft.Colors.PRIMARY,
                        ),
                        ft.Icon(
                            ft.Icons.ARROW_FORWARD,
                            size=14,
                            color=ft.Colors.PRIMARY,
                        ),
                    ],
                    spacing=5,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ],
            spacing=10,
            tight=True,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        front.expand = True
        front.alignment = ft.MainAxisAlignment.CENTER
        front.horizontal_alignment = ft.CrossAxisAlignment.STRETCH
        front.transform = _reaction_face_transform(False)
        card = ft.Container(
            content=front,
            height=_CARD_HEIGHT,
            width=float("inf"),
            transform=_reaction_transform(0),
            padding=11,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border=ft.Border.all(1, _CARD_BORDER),
            border_radius=10,
            tooltip="Integrated · internally modeled · external verification not implied",
            on_hover=self._on_reaction_card_hover,
            data=reaction.id,
        )
        wrapper = ft.Container(
            col={"xs": 12, "sm": 6, "md": 6, "lg": 4, "xl": 3},
            content=ft.GestureDetector(
                content=card,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=lambda _, item_id=reaction.id: self._toggle_reaction_card(item_id),
                data=reaction.id,
            ),
            scale=ft.Scale(scale_x=1),
            animate_scale=ft.Animation(
                _FLIP_HALF_MS,
                ft.AnimationCurve.EASE_IN,
            ),
            data=reaction.id,
        )
        self._reaction_states[reaction.id] = _ReactionCardState(
            reaction=reaction,
            wrapper=wrapper,
            card=card,
            front=front,
        )
        return wrapper

    def _build_reaction_back(self, state: _ReactionCardState) -> ft.Control:
        reaction = state.reaction
        reactants = [
            f"{ELEMENTS_BY_NUMBER[number].symbol} × {count}"
            for number, count in sorted(reaction.reactant_atom_counts.items())
            if number in ELEMENTS_BY_NUMBER
        ]
        primary_product = reaction.products[0]
        product_name = product_display_name(primary_product.formula)
        image_frame = ft.Container(
            content=ft.Text(
                "Loading product photo...",
                size=12,
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            height=104,
            alignment=ft.Alignment.CENTER,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border_radius=8,
        )
        attribution = ft.Text(
            "Image provided by Wikimedia Commons",
            size=9,
            color=ft.Colors.ON_SURFACE_VARIANT,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        )
        source_link = ft.TextButton(
            content="Image source",
            disabled=True,
            style=ft.ButtonStyle(padding=0),
        )
        header = ft.Row(
            controls=[
                ft.Text(
                    reaction.name,
                    size=14,
                    weight=ft.FontWeight.W_600,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                    expand=True,
                ),
                ft.IconButton(
                    icon=ft.Icons.CLOSE,
                    icon_size=16,
                    width=28,
                    height=28,
                    tooltip="Flip back",
                    on_click=lambda _, item_id=reaction.id: self._flip_reaction_back(item_id),
                ),
            ],
            spacing=4,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        controls: list[ft.Control] = [
            header,
            ft.Column(
                controls=[
                    _detail_label(f"Main product · {product_name}"),
                    image_frame,
                    attribution,
                    source_link,
                ],
                spacing=4,
                tight=True,
            ),
            ft.Column(
                controls=[_detail_label("Reactants"), _detail_chips(reactants)],
                spacing=3,
                tight=True,
            ),
            ft.Column(
                controls=[
                    _detail_label("Conditions"),
                    ft.Text(
                        reaction.conditions or "No conditions documented.",
                        size=12,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                ],
                spacing=3,
                tight=True,
            ),
        ]
        if isinstance(self._page, ft.Page):
            self._page.run_task(
                self._load_reaction_product_image,
                primary_product.formula,
                image_frame,
                attribution,
                source_link,
            )
        if self._on_open_in_lab is not None:
            controls.append(
                ft.OutlinedButton(
                    content="Open in Laboratory",
                    icon=ft.Icons.SCIENCE_ROUNDED,
                    height=36,
                    on_click=lambda _, item_id=reaction.id: self._open_reaction_in_lab(item_id),
                )
            )
        return ft.Column(
            controls=controls,
            spacing=8,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    async def _load_reaction_product_image(
        self,
        formula: str,
        image_frame: ft.Container,
        attribution: ft.Text,
        source_link: ft.TextButton,
    ) -> None:
        try:
            product_image = await get_reaction_product_image(formula)
        except Exception:
            product_image = None

        if product_image is None:
            image_frame.content = ft.Text(
                "No product photo available.",
                size=12,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
            attribution.value = "No Wikimedia Commons image found"
            source_link.disabled = True
        else:
            image_frame.content = ft.Image(
                src=product_image.thumbnail_url,
                width=float("inf"),
                height=104,
                fit=ft.BoxFit.COVER,
                border_radius=8,
            )
            attribution.value = product_image.attribution
            source_link.url = product_image.source_url
            source_link.disabled = False
        image_frame.update()
        attribution.update()
        source_link.update()

    def _set_reaction_face(self, state: _ReactionCardState, flipped: bool) -> None:
        if flipped and state.back is None:
            state.back = self._build_reaction_back(state)
        face = state.back if flipped else state.front
        face.transform = _reaction_face_transform(flipped)
        state.flipped = flipped
        state.card.content = face
        state.card.tooltip = None if flipped else (
            "Integrated · internally modeled · external verification not implied"
        )

    def _toggle_reaction_card(self, reaction_id: str) -> None:
        state = self._reaction_states.get(reaction_id)
        if state is None or any(item.busy for item in self._reaction_states.values()):
            return
        if self._flipped_reaction_id == reaction_id and state.flipped:
            self._flip_reaction_back(reaction_id)
            return
        if self._flipped_reaction_id is not None:
            previous = self._reaction_states.get(self._flipped_reaction_id)
            if previous is not None:
                if previous.busy:
                    return
                self._set_reaction_face(previous, False)
                previous.angle = 0
                previous.card.transform = _reaction_transform(0)
            self._flipped_reaction_id = None
        self._animate_reaction_flip(state, True)

    def _flip_reaction_back(self, reaction_id: str) -> None:
        state = self._reaction_states.get(reaction_id)
        if state is None or state.busy or not state.flipped:
            return
        self._animate_reaction_flip(state, False)

    def _animate_reaction_flip(
        self,
        state: _ReactionCardState,
        flipped: bool,
    ) -> None:
        if self._page is None:
            self._set_reaction_face(state, flipped)
            state.angle = pi if flipped else 0
            state.card.transform = _reaction_transform(state.angle)
            self._flipped_reaction_id = state.reaction.id if flipped else None
            return

        state.busy = True
        self._page.run_task(self._finish_reaction_flip, state, flipped)

    async def _finish_reaction_flip(
        self,
        state: _ReactionCardState,
        flipped: bool,
    ) -> None:
        start_angle = state.angle
        target_angle = pi if flipped else 0
        frame_count = max(1, round(_FLIP_HALF_MS / _FLIP_FRAME_MS))
        face_changed = False
        for frame in range(1, frame_count + 1):
            await asyncio.sleep((_FLIP_HALF_MS / frame_count) / 1000)
            progress = frame / frame_count
            state.angle = start_angle + (target_angle - start_angle) * progress
            if not face_changed and progress >= 0.5:
                self._set_reaction_face(state, flipped)
                face_changed = True
            state.card.transform = _reaction_transform(state.angle)
            try:
                state.card.update()
            except RuntimeError:
                pass
        if not face_changed:
            self._set_reaction_face(state, flipped)
        state.angle = target_angle
        state.card.transform = _reaction_transform(target_angle)
        state.busy = False
        self._flipped_reaction_id = state.reaction.id if flipped else None

    def _reset_reaction_cards(self) -> None:
        for state in self._reaction_states.values():
            self._set_reaction_face(state, False)
            state.busy = False
            state.angle = 0
            state.card.transform = _reaction_transform(0)
        self._flipped_reaction_id = None

    def _open_reaction_in_lab(self, reaction_id: str) -> None:
        if self._on_open_in_lab is None:
            return
        self._on_open_in_lab(reaction_id)
        self._reset_reaction_cards()

    def _on_reaction_card_hover(self, event: ft.ControlEvent) -> None:
        card = event.control
        state = self._reaction_states.get(card.data)
        if state is None or state.busy or state.flipped:
            return

        hovered = event.data == "true"
        reaction_id = card.data
        if (reaction_id in self._hovered_reaction_ids) == hovered:
            return
        if hovered:
            self._hovered_reaction_ids.add(reaction_id)
        else:
            self._hovered_reaction_ids.discard(reaction_id)

        card.scale = 1.015 if hovered else 1
        card.bgcolor = (
            ft.Colors.SURFACE_CONTAINER_HIGHEST
            if hovered
            else ft.Colors.SURFACE_CONTAINER_HIGH
        )
        card.border = ft.Border.all(
            1,
            ft.Colors.PRIMARY if hovered else _CARD_BORDER,
        )
        card.update()

    def _refresh_integrated_catalog(self, query: str) -> None:
        self._hovered_reaction_ids.clear()
        self._reaction_states = {}
        self._flipped_reaction_id = None
        needle = query.strip().casefold()
        reactions = [
            reaction
            for reaction in KNOWN_REACTIONS
            if not needle
            or needle in reaction.name.casefold()
            or needle in reaction.equation.casefold()
        ]
        self._reaction_cards = [self._reaction_card(reaction) for reaction in reactions]
        self._integrated_list.opacity = 0
        self._integrated_list.scale = 0.99
        self._integrated_list.controls = self._reaction_cards or [
            ft.Text("No integrated models match this search.")
        ]
        try:
            self._integrated_list.update()
            self._integrated_list.opacity = 1
            self._integrated_list.scale = 1
            self._integrated_list.update()
        except RuntimeError:
            self._integrated_list.opacity = 1
            self._integrated_list.scale = 1

    def _refresh_catalog_list(self) -> None:
        controls: list[ft.Control] = []
        self._catalog_entry_rows = []
        for catalog in self._catalogs:
            count = len(catalog.entries)
            if self._pending_delete == catalog.slug:
                controls.append(
                    ft.Container(
                        content=ft.Column(
                            controls=[
                                ft.Text(
                                    f"Delete {catalog.name}?",
                                    weight=ft.FontWeight.W_600,
                                ),
                                ft.Text("This removes its saved JSON file."),
                                ft.Row(
                                    controls=[
                                        ft.OutlinedButton(
                                            content="Confirm delete",
                                            on_click=lambda _, slug=catalog.slug: self._delete_catalog(slug),
                                        ),
                                        ft.TextButton(
                                            content="Cancel",
                                            on_click=lambda _: self._cancel_delete(),
                                        ),
                                    ],
                                    wrap=True,
                                ),
                            ],
                            spacing=8,
                        ),
                        padding=12,
                        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                        border_radius=10,
                    )
                )
                continue

            entry_controls: list[ft.Control] = []
            if catalog.enabled:
                for entry in catalog.entries:
                    entry_controls.append(
                        ft.Container(
                            content=ft.Column(
                                controls=[
                                    ft.Text(
                                        str(entry["name"]),
                                        weight=ft.FontWeight.W_600,
                                    ),
                                    *(
                                        [ft.Text(str(entry["equation"]), color=ft.Colors.PRIMARY)]
                                        if entry.get("equation")
                                        else []
                                    ),
                                    *(
                                        [ft.Text(str(entry["description"]), color=ft.Colors.ON_SURFACE_VARIANT)]
                                        if entry.get("description")
                                        else []
                                    ),
                                    ft.Text(
                                        "Reference only · not simulated",
                                        size=11,
                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                    ),
                                ],
                                spacing=4,
                            ),
                            width=self._reaction_card_width(),
                            padding=10,
                            bgcolor=ft.Colors.SURFACE,
                            border_radius=8,
                        )
                    )
            else:
                entry_controls.append(
                    ft.Text(
                        "Catalog hidden. Its saved entries are preserved.",
                        color=ft.Colors.ON_SURFACE_VARIANT,
                    )
                )

            entry_row = ft.Row(
                controls=entry_controls,
                spacing=12,
                run_spacing=12,
                wrap=True,
            )
            self._catalog_entry_rows.append(entry_row)
            controls.append(
                ft.Container(
                    content=ft.Column(
                        controls=[
                            ft.Row(
                                controls=[
                                    ft.Column(
                                        controls=[
                                            ft.Text(
                                                catalog.name,
                                                weight=ft.FontWeight.W_600,
                                            ),
                                            ft.Text(
                                                f"{count} reference entr{'y' if count == 1 else 'ies'}",
                                                size=12,
                                                color=ft.Colors.ON_SURFACE_VARIANT,
                                            ),
                                        ],
                                        spacing=2,
                                        expand=True,
                                    ),
                                    ft.Switch(
                                        value=catalog.enabled,
                                        on_change=lambda event, slug=catalog.slug: self._set_enabled(
                                            slug, event.control.value
                                        ),
                                    ),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            ft.Row(
                                controls=[
                                    ft.TextButton(
                                        content="Export JSON",
                                        icon=ft.Icons.DOWNLOAD,
                                        on_click=lambda _, slug=catalog.slug: self._export_catalog(slug),
                                    ),
                                    ft.TextButton(
                                        content="Delete",
                                        icon=ft.Icons.DELETE_OUTLINE,
                                        on_click=lambda _, slug=catalog.slug: self._ask_delete(slug),
                                    ),
                                ],
                                wrap=True,
                            ),
                            entry_row,
                        ],
                        spacing=8,
                    ),
                    padding=12,
                    bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                    border_radius=10,
                )
            )
        if not controls:
            controls.append(
                ft.Text("No personal catalogs yet.", color=ft.Colors.ON_SURFACE_VARIANT)
            )
        self._catalog_list.controls = controls

    def _import_catalog(self) -> None:
        try:
            if not (self._import_json.value or "").strip():
                raise ValueError("Paste catalog JSON before importing.")
            data = json.loads(self._import_json.value)
            catalog = import_catalog_data(data)
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            self._status.value = f"Import failed: {error}"
            self._status.color = ft.Colors.ERROR
            self.update()
            return
        self._catalogs = load_catalogs()
        self._refresh_catalog_list()
        self._import_json.value = ""
        self._status.value = f"Imported {catalog.name}. Entries remain reference-only."
        self._status.color = ft.Colors.ON_SURFACE_VARIANT
        self.update()

    def _clear_import(self) -> None:
        self._import_json.value = ""
        self._status.value = "JSON input cleared."
        self.update()

    def _set_enabled(self, slug: str, enabled: bool) -> None:
        for catalog in self._catalogs:
            if catalog.slug == slug:
                catalog.enabled = enabled
                save_catalog(catalog)
                break
        self._catalogs = load_catalogs()
        self._refresh_catalog_list()
        self._status.value = "Catalog visibility updated. Simulator models are unchanged."
        self.update()

    def _ask_delete(self, slug: str) -> None:
        self._pending_delete = slug
        self._refresh_catalog_list()
        self.update()

    def _cancel_delete(self) -> None:
        self._pending_delete = None
        self._refresh_catalog_list()
        self.update()

    def _delete_catalog(self, slug: str) -> None:
        delete_catalog(slug)
        self._pending_delete = None
        self._catalogs = load_catalogs()
        self._refresh_catalog_list()
        self._status.value = "Catalog deleted."
        self.update()

    def _export_catalog(self, slug: str) -> None:
        try:
            self._export_slug = slug
            self._export_json.value = export_catalog_data(slug)
            self._export_json.visible = True
            self._status.value = "JSON export prepared below. Copy its contents to save it."
            self._status.color = ft.Colors.ON_SURFACE_VARIANT
        except (OSError, ValueError, json.JSONDecodeError) as error:
            self._status.value = f"Export failed: {error}"
            self._status.color = ft.Colors.ERROR
        self.update()
