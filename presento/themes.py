"""Colour themes shared by the PPTX exporter and the HTML preview.

Each value is a hex string without '#'. Keep the keys stable: the frontend
CSS mirrors them exactly (static/styles.css, .theme-* blocks).
"""

THEMES = {
    "midnight": {
        "label": "Midnight",
        "bg": "0B1220",
        "surface": "121D2F",
        "text": "F1F5F9",
        "muted": "8FA3BF",
        "accent": "38BDF8",
        "rule": "1E2E45",
        "watermark": "16233A",
    },
    "sand": {
        "label": "Sand",
        "bg": "FBF7EF",
        "surface": "F2E9DA",
        "text": "241D14",
        "muted": "7A6A56",
        "accent": "B4562A",
        "rule": "E3D5BE",
        "watermark": "EFE4D1",
    },
    "ocean": {
        "label": "Ocean",
        "bg": "FFFFFF",
        "surface": "EEF5F6",
        "text": "0B1F2A",
        "muted": "5A7382",
        "accent": "0E7C86",
        "rule": "DCE8EB",
        "watermark": "EDF3F4",
    },
    "graphite": {
        "label": "Graphite",
        "bg": "17191E",
        "surface": "21242B",
        "text": "F5F5F7",
        "muted": "9AA0AB",
        "accent": "F0B429",
        "rule": "2C3038",
        "watermark": "23262D",
    },
}

DEFAULT_THEME = "midnight"


def get(theme: str) -> dict:
    return THEMES.get((theme or "").strip().lower(), THEMES[DEFAULT_THEME])
