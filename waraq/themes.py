"""Brand constants and colour themes.

Waraq (ورق) — ink, paper, one accent. Every theme is a variation inside that
palette, so a deck always looks like it came from the same studio.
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
        "bg": "F4EFE6", "surface": "EAE1D2", "text": "14161A", "muted": "6E6459",
        "accent": "C2542A", "hairline": "D8CDBC", "ghost": "E4DACA",
        "invert_bg": "14161A", "invert_text": "F4EFE6", "invert_muted": "B9AFA2",
        "invert_accent": "E0703F",
    },
    "ink": {
        "label": "Ink",
        "bg": "14161A", "surface": "1F2126", "text": "F4EFE6", "muted": "A79E92",
        "accent": "E0703F", "hairline": "2E3138", "ghost": "24272D",
        "invert_bg": "F4EFE6", "invert_text": "14161A", "invert_muted": "6E6459",
        "invert_accent": "C2542A",
    },
    "chalk": {
        "label": "Chalk",
        "bg": "FCFAF6", "surface": "F1EBE0", "text": "14161A", "muted": "6E6459",
        "accent": "C2542A", "hairline": "E2D8C8", "ghost": "EFE7DA",
        "invert_bg": "14161A", "invert_text": "F4EFE6", "invert_muted": "B9AFA2",
        "invert_accent": "E0703F",
    },
    "clay": {
        "label": "Clay",
        "bg": "E9DFD0", "surface": "F6F1E8", "text": "14161A", "muted": "5F5548",
        "accent": "9E431F", "hairline": "D2C5B2", "ghost": "DCCFBB",
        "invert_bg": "14161A", "invert_text": "F4EFE6", "invert_muted": "B9AFA2",
        "invert_accent": "E0703F",
    },
}

DEFAULT_THEME = "paper"


def get(theme: str) -> dict:
    return THEMES.get((theme or "").strip().lower(), THEMES[DEFAULT_THEME])
