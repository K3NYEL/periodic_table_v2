CATEGORY_COLORS = {
    "Alkali metal": "#68470D",
    "Alkaline earth metal": "#806116",
    "Transition metal": "#701522",
    "Post-transition metal": "#063B61",
    "Metalloid": "#00635B",
    "Nonmetal": "#315719",
    "Halogen": "#35601C",
    "Noble gas": "#3D214C",
    "Lanthanoid": "#4A3321",
    "Actinoid": "#652642",
}

CATEGORY_COLORS_LIGHT = {
    "Alkali metal": "#FFE0B2",
    "Alkaline earth metal": "#FFF1B8",
    "Transition metal": "#FFCDD2",
    "Post-transition metal": "#BBDEFB",
    "Metalloid": "#B2DFDB",
    "Nonmetal": "#C8E6C9",
    "Halogen": "#DCEDC8",
    "Noble gas": "#E1BEE7",
    "Lanthanoid": "#D7CCC8",
    "Actinoid": "#F8BBD0",
}

STATE_COLORS_DARK = {
    "Solid": "#D1D5DB",
    "Liquid": "#51A8FF",
    "Gas": "#FF4545",
    "Unknown": "#858B91",
}
STATE_COLORS_LIGHT = {
    "Solid": "#6B7280",
    "Liquid": "#1D6FD8",
    "Gas": "#D93025",
    "Unknown": "#858B91",
}

# Backwards-compatible public name used by existing views.
PHASE_COLORS = STATE_COLORS_DARK
PHASES = ("Solid", "Liquid", "Gas", "Unknown")

CELL_NUMBER_TEXT_DARK = "#CBD5E1"
CELL_NAME_TEXT_DARK = "#D1D5DB"
CELL_TEXT_LIGHT = "#1F2937"

def category_color(category: str, is_dark: bool) -> str:
    palette = CATEGORY_COLORS if is_dark else CATEGORY_COLORS_LIGHT
    return palette[category]

def state_color(state: str, is_dark: bool) -> str:
    palette = STATE_COLORS_DARK if is_dark else STATE_COLORS_LIGHT
    return palette[state]
