import flet as ft


def is_dark(page: ft.Page) -> bool:
    """Resolve the effective brightness for explicit and system theme modes."""
    theme_mode = page.theme_mode or ft.ThemeMode.SYSTEM
    if theme_mode == ft.ThemeMode.DARK:
        return True
    if theme_mode == ft.ThemeMode.LIGHT:
        return False
    return getattr(page, "platform_brightness", None) == ft.Brightness.DARK
