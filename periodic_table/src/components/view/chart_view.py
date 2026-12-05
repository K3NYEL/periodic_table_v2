"""Reference catalog page (the existing /chart route)."""

import json

import flet as ft

from laboratory.reaction_catalog import KNOWN_REACTIONS
from laboratory.reference_catalogs import (
    delete_catalog,
    export_catalog_data,
    import_catalog_data,
    load_catalogs,
    save_catalog,
)

_CARD_BACKGROUND = ft.Colors.SURFACE_CONTAINER_LOW
_CARD_BORDER = ft.Colors.OUTLINE_VARIANT


class Chart(ft.Container):
    """Browse integrated educational models and manage reference-only catalogs."""

    def __init__(self, page: ft.Page | None = None):
        self._page = page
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
        self._integrated_list = ft.Column(spacing=8)
        self._refresh_catalog_list()
        self._refresh_integrated_catalog("")
        super().__init__(
            content=self._build_content(),
            expand=True,
            padding=0,
            margin=0,
        )

    def _build_content(self) -> ft.Column:
        return ft.Column(
            controls=[
                ft.Container(
                    content=ft.Text(
                        "Catalog",
                        size=30,
                        weight=ft.FontWeight.BOLD,
                        color=ft.Colors.ON_SURFACE,
                    ),
                    padding=ft.Padding.symmetric(horizontal=20, vertical=15),
                ),
                ft.Divider(height=1, thickness=1),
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

    def _card(self, title: str, subtitle: str, controls: list[ft.Control]) -> ft.Container:
        return ft.Container(
            content=ft.Column(
                controls=[
                    ft.Text(title, size=20, weight=ft.FontWeight.BOLD),
                    ft.Text(subtitle, color=ft.Colors.ON_SURFACE_VARIANT),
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
            "Built-in reference models. The list shows names and balanced equations only; it does not provide experimental procedures.",
            [self._search, self._integrated_list],
        )

    def _user_catalog_card(self) -> ft.Container:
        return self._card(
            "My reference catalogs",
            "Import and organize JSON reference entries. Imported entries are never registered as executable reaction models.",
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

    def _refresh_integrated_catalog(self, query: str) -> None:
        needle = query.strip().casefold()
        reactions = [
            reaction
            for reaction in KNOWN_REACTIONS
            if not needle
            or needle in reaction.name.casefold()
            or needle in reaction.equation.casefold()
        ]
        self._integrated_list.controls = [
            ft.Container(
                content=ft.Column(
                    controls=[
                        ft.Text(
                            reaction.name,
                            weight=ft.FontWeight.W_600,
                            color=ft.Colors.ON_SURFACE,
                        ),
                        ft.Text(
                            reaction.equation,
                            size=16,
                            color=ft.Colors.PRIMARY,
                        ),
                        ft.Text(
                            "Integrated · internally modeled · external verification not implied",
                            size=12,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=4,
                    tight=True,
                ),
                padding=12,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                border_radius=10,
            )
            for reaction in reactions
        ]
        if not reactions:
            self._integrated_list.controls = [
                ft.Text("No integrated models match this search.")
            ]

    def _refresh_catalog_list(self) -> None:
        controls: list[ft.Control] = []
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
                            padding=10,
                            bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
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
                            *entry_controls,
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
