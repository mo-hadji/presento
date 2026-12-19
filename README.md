---
title: Presento
emoji: 🎤
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# Presento — presentation generator (first working version)

Type a topic, pick a language (AR / EN / FR) and a theme, get a complete
presentation you can download as **PPTX** or **PDF**.

Runs locally, no account needed, no network calls, no AI model yet.

```
python3 app.py            # then open http://127.0.0.1:8777
```

Requirements: Python 3.10+, `python-pptx` (`requirements.txt` pins the tested
versions), LibreOffice (`soffice`) for the PDF export, and a font with Arabic
glyphs (Noto Sans Arabic) on the machine that exports. Details and install
lines: **REQUIREMENTS.md**. Everything else is the standard library.

## What it does

- **One-page app** (`static/`): chat-style topic box, four colour themes, three
  lengths, and a live preview of every slide. Click a slide to enlarge it.
- **Interface language** (EN / FR / AR, switch in the top bar): every label,
  button, heading, placeholder, empty state and status message comes from one
  string table in `static/i18n.js`. Picking a language sets `lang` and `dir` on
  `<html>`, so the Arabic shell is fully right-to-left (chat column, stage,
  composer, arrow icons), not just translated text.
- **Deck language** is separate: it follows the shell by default (the `Auto`
  option in the composer) and can be set on its own to AR / EN / FR.
- **Deck planning** (`presento/engine.py`): detects the language when set to
  Auto, sorts the topic into one of six domains (business, technology,
  education, health, environment, society) plus a general fallback, then builds
  title → agenda → five content slides → next steps → takeaways → closing.
  Length presets: short 7 slides, standard 10, detailed 12. Typing "8 slides"
  in the topic also works.
- **PPTX export** (`presento/export_pptx.py`): a real 16:9 `.pptx` written with
  python-pptx, one text box per element, no placeholder layouts. Arabic decks
  use `<a:pPr rtl="1">`, right alignment, mirrored geometry, and the complex
  script font, so the text stays real Unicode (copyable and editable in
  PowerPoint) and the reader does the shaping.
- **PDF export** (`presento/export_pdf.py`): LibreOffice converts the same PPTX,
  so both files always match. Fails loudly if `soffice` is missing.

## Layout

```
app.py                 local web server (stdlib http.server)
requirements.txt       pinned python deps (python-pptx, lxml, Pillow)
REQUIREMENTS.md        machine setup: Python, LibreOffice, Arabic font
cli.py                 build decks without the UI
presento/engine.py     topic -> deck model, language/category detection, MODEL SWAP POINT
presento/content.py    every string the generator writes (3 languages x 6 domains)
presento/themes.py     colour palettes shared by PPTX and the preview
presento/export_pptx.py
presento/export_pdf.py
static/                index.html, styles.css, app.js, i18n.js (UI strings)
samples/               three exported decks (ar / fr / en), pptx + pdf
```

## Wiring in Gemini later

`presento/engine.py` → `generate_deck_with_model()`. It is called before the
template planner and returns `None` today. Give it a Gemini call that returns
the deck shape documented at the top of `engine.py` (or `None` to fall back),
then `validate_deck()` keeps a bad response from reaching the exporters.

## Known limits (this version)

- Content comes from hand-written templates per domain, so two topics in the
  same domain share slide structure. The Gemini hook fixes that.
- The deck does not know facts about the topic (no numbers, no sources, no
  citations). It gives structure and talking points, not research.
- Arabic font in the PPTX is set to `Noto Sans Arabic`; machines without it
  substitute another Arabic-capable font (PowerPoint and Google Slides both do
  this cleanly). Arial would be the most portable alternative if that ever looks
  off on a specific machine.
- PDF export needs LibreOffice installed wherever the app runs.
- No accounts, no database, nothing saved: each download is built on request.
  The interface language is not remembered between reloads either (no storage);
  it defaults to English.

## Sample decks

`samples/` holds the three decks used to check the exporters:

| file | topic | language |
| --- | --- | --- |
| `ar-renewable-energy-morocco` | الطاقة المتجددة في المغرب | Arabic, RTL |
| `fr-transformation-numerique-pme` | La transformation numérique des PME | French |
| `en-ai-in-education` | How AI is changing education | English |
