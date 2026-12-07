"""Reference catalog page (the existing /chart route)."""

import json
from collections.abc import Callable

import flet as ft

from domain.elements import ELEMENTS_BY_NUMBER
from laboratory.reaction_catalog import KNOWN_REACTIONS
from laboratory.reference_catalogs import (
    delete_catalog,
    export_catalog_data,
    import_catalog_data,
    load_catalogs,
    save_catalog,
)

_CARD_BACKGROUND = ft.Colors.SURFACE
_CARD_BORDER = ft.Colors.OUTLINE_VARIANT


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
        self._dialog_open = False
        self._dialog_content: ft.Container | None = None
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
        card = ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(
                        reaction.name,
                        weight=ft.FontWeight.W_600,
                        color=ft.Colors.ON_SURFACE,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Text(
                        reaction.equation,
                        size=16,
                        color=ft.Colors.PRIMARY,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Container(
                        content=ft.Text(
                            "Integrated",
                            size=11,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                        border=ft.Border.all(1, _CARD_BORDER),
                        border_radius=20,
                    ),
                ],
                spacing=3,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            height=88,
            width=float("inf"),
            scale=1,
            animate_scale=ft.Animation(130, ft.AnimationCurve.EASE_OUT),
            padding=11,
            bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
            border=ft.Border.all(1, _CARD_BORDER),
            border_radius=10,
            tooltip=(
                "Integrated · internally modeled · external verification not implied"
            ),
            on_hover=self._on_reaction_card_hover,
            data=reaction.id,
        )
        return ft.Container(
            col={"xs": 12, "sm": 6, "md": 4, "xl": 3},
            content=ft.GestureDetector(
                content=card,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap=lambda _, item=reaction: self._show_reaction_details(item),
                data=reaction.id,
            ),
        )

    def _on_reaction_card_hover(self, event: ft.ControlEvent) -> None:
        card = event.control
        if self._dialog_open:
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

    def _on_reaction_dialog_dismiss(self, _event: ft.ControlEvent) -> None:
        self._dialog_open = False

    def _close_reaction_dialog(self) -> None:
        if self._dialog_content is None or self._page is None:
            if self._page is not None:
                self._page.pop_dialog()
            return
        self._dialog_content.opacity = 0
        self._dialog_content.scale = 0.985
        try:
            self._dialog_content.update()
            self._page.run_task(self._pop_reaction_dialog_after_animation)
        except RuntimeError:
            self._page.pop_dialog()

    async def _pop_reaction_dialog_after_animation(self) -> None:
        import asyncio

        await asyncio.sleep(0.15)
        if self._page is not None and self._dialog_open:
            self._page.pop_dialog()

    def _show_reaction_details(self, reaction) -> None:
        if self._page is None or self._dialog_open:
            return
        self._dialog_open = True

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
                        content=ft.Text(value, size=14),
                        padding=ft.Padding.symmetric(horizontal=9, vertical=5),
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

        reactants = [
            f"{ELEMENTS_BY_NUMBER[number].symbol} × {count}"
            for number, count in sorted(reaction.reactant_atom_counts.items())
            if number in ELEMENTS_BY_NUMBER
        ]
        products = [
            f"{product.coefficient} × {product.formula}"
            for product in reaction.products
        ]
        details = ft.Column(
            controls=[
                ft.Text(
                    reaction.equation,
                    size=18,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.PRIMARY,
                ),
                ft.Column(
                    controls=[
                        _detail_label("Reactants"),
                        _detail_chips(reactants),
                    ],
                    spacing=3,
                    tight=True,
                ),
                ft.Column(
                    controls=[
                        _detail_label("Products"),
                        _detail_chips(products),
                    ],
                    spacing=3,
                    tight=True,
                ),
                ft.Column(
                    controls=[
                        _detail_label("Conditions"),
                        ft.Text(
                            reaction.conditions or "No conditions documented.",
                            size=14,
                        ),
                    ],
                    spacing=3,
                    tight=True,
                ),
            ],
            spacing=9,
            tight=True,
        )
        page_width = getattr(self._page, "width", None) or 440
        dialog_width = min(400, max(160, page_width - 48))
        actions: list[ft.Control] = [
            ft.TextButton(
                content="Close",
                height=40,
                on_click=lambda _: self._close_reaction_dialog(),
            )
        ]
        if self._on_open_in_lab is not None:
            actions.append(
                ft.OutlinedButton(
                    content="Open in Laboratory",
                    icon=ft.Icons.SCIENCE_ROUNDED,
                    height=40,
                    on_click=lambda _, reaction_id=reaction.id: self._on_open_in_lab(
                        reaction_id
                    ),
                )
            )
        self._dialog_content = ft.Container(
            width=dialog_width,
            content=details,
            opacity=0,
            scale=0.985,
            animate_opacity=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            animate_scale=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
        )
        self._page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text(reaction.name),
                content=self._dialog_content,
                content_padding=20,
                actions=actions,
                actions_alignment=ft.MainAxisAlignment.END,
                actions_padding=16,
                on_dismiss=self._on_reaction_dialog_dismiss,
            )
        )
        self._dialog_content.opacity = 1
        self._dialog_content.scale = 1
        self._dialog_content.update()

    def _refresh_integrated_catalog(self, query: str) -> None:
        self._hovered_reaction_ids.clear()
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
