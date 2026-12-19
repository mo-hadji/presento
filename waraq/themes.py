"""Brand constants and colour themes.

Waraq (ورق) — ink, paper, one accent. Every theme is a variation inside that
palette, so a deck always looks like it came from the same studio.

Two families of colour live here: the paper (bg, card, text, accent) and the
illustration panel (navy, panel, tint). The panel is deep navy in every theme
because the illustrations are drawn cream-on-navy — one set of pictures, four
moods, no per-theme artwork.
"""

BRAND = "Waraq"
BRAND_AR = "ورق"
OWNER = "Mohamed Hadji"
COPYRIGHT = "© 2026 Waraq"

TAGLINE = {
    "en": "From idea to deck",
    "fr": "De l'idée à la présentation",
    "ar": "من الفكرة للعرض",
}

# Fonts. The first is used for display/headings, the second for body text.
# Arabic decks use Naskh for headings (editorial) and Sans for body; Latin
# decks use Georgia/Calibri, which exist on Windows, macOS and (via metric
# compatible substitutes) on Linux.
FONTS = {
    "latin": {"serif": "Georgia", "sans": "Calibri"},
    "ar": {"serif": "Noto Naskh Arabic", "sans": "Noto Sans Arabic"},
}

THEMES = {
    "paper": {
        "label": "Paper",
        "bg": "F4EFE6", "surface": "EAE1D2", "card": "FFFCF7", "text": "14161A",
        "muted": "6E6459", "accent": "C2542A", "hairline": "E0D6C6", "ghost": "E4DACA",
        "navy": "1B2440", "panel": "1B2440", "panel_deep": "141B33",
        "tint": "F3DFD4", "on_panel": "F4EFE6",
        "invert_bg": "14161A", "invert_surface": "1F2126", "invert_card": "23262D",
        "invert_text": "F4EFE6", "invert_muted": "B9AFA2", "invert_accent": "E0703F",
        "invert_hairline": "2E3138", "invert_navy": "0E1220",
        "invert_panel": "1D2337", "invert_panel_deep": "171C2B",
        "invert_tint": "3B2A23", "invert_on_panel": "F4EFE6",
    },
    "ink": {
        "label": "Ink",
        "bg": "14161A", "surface": "1F2126", "card": "23262D", "text": "F4EFE6",
        "muted": "A79E92", "accent": "E0703F", "hairline": "2E3138", "ghost": "24272D",
        "navy": "1D2337", "panel": "1D2337", "panel_deep": "171C2B",
        "tint": "3B2A23", "on_panel": "F4EFE6",
        "invert_bg": "F4EFE6", "invert_surface": "EAE1D2", "invert_card": "FFFCF7",
        "invert_text": "14161A", "invert_muted": "6E6459", "invert_accent": "C2542A",
        "invert_hairline": "E0D6C6", "invert_navy": "1B2440",
        "invert_panel": "1B2440", "invert_panel_deep": "141B33",
        "invert_tint": "F3DFD4", "invert_on_panel": "F4EFE6",
    },
    "chalk": {
        "label": "Chalk",
        "bg": "FCFAF6", "surface": "F2ECE2", "card": "FFFFFF", "text": "14161A",
        "muted": "6E6459", "accent": "C2542A", "hairline": "E6DCCC", "ghost": "EFE7DA",
        "navy": "1B2440", "panel": "1B2440", "panel_deep": "141B33",
        "tint": "F5E1D6", "on_panel": "F4EFE6",
        "invert_bg": "14161A", "invert_surface": "1F2126", "invert_card": "23262D",
        "invert_text": "F4EFE6", "invert_muted": "B9AFA2", "invert_accent": "E0703F",
        "invert_hairline": "2E3138", "invert_navy": "0E1220",
        "invert_panel": "1D2337", "invert_panel_deep": "171C2B",
        "invert_tint": "3B2A23", "invert_on_panel": "F4EFE6",
    },
    "clay": {
        "label": "Clay",
        "bg": "E9DFD0", "surface": "F6F1E8", "card": "FAF5EC", "text": "14161A",
        "muted": "5F5548", "accent": "9E431F", "hairline": "D8CBBA", "ghost": "DCCFBB",
        "navy": "232A45", "panel": "232A45", "panel_deep": "1A2038",
        "tint": "ECD6C8", "on_panel": "F4EFE6",
        "invert_bg": "14161A", "invert_surface": "1F2126", "invert_card": "23262D",
        "invert_text": "F4EFE6", "invert_muted": "B9AFA2", "invert_accent": "E0703F",
        "invert_hairline": "2E3138", "invert_navy": "0E1220",
        "invert_panel": "1D2337", "invert_panel_deep": "171C2B",
        "invert_tint": "3B2A23", "invert_on_panel": "F4EFE6",
    },
}

DEFAULT_THEME = "paper"


def get(theme: str) -> dict:
    return THEMES.get((theme or "").strip().lower(), THEMES[DEFAULT_THEME])
