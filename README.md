# Waraq — ورق

**من الفكرة للعرض · De l'idée à la présentation · From idea to deck**

Type a topic, get a designed deck. Waraq writes the outline, lays the slides
out on a real grid and hands back a `.pptx` and a `.pdf`, in Arabic (right to
left), French or English.

Mohamed Hadji · © 2026 Waraq

---

## Quick start

```bash
cd waraq
pip install -r requirements.txt
python3 app.py                 # http://127.0.0.1:8777
```

No framework, no build step: the server is Python's standard library and the
interface is three static files.

Without a model key the app still works — it plans the deck from templates.
To let Gemini write the content:

```bash
export GEMINI_API_KEY="…"      # environment only, never a file in the repo
python3 app.py
```

The interface shows whether the model is on, next to the language switch.

### Command line

```bash
python3 cli.py "الطاقة المتجددة في المغرب" --lang ar --theme paper --out samples/ar-renewable-energy-morocco --pdf
python3 cli.py "La transformation numérique des PME" --lang fr --theme clay  --out samples/fr-transformation-numerique-pme --pdf
python3 cli.py "How AI is changing education" --lang en --theme ink --out samples/en-ai-in-education --pdf
python3 cli.py "any topic" --no-ai          # templates only
```

`--lang` takes `ar`, `en`, `fr` or `auto` (detects from the topic text).
`--theme` takes `paper`, `ink`, `chalk`, `clay`.

---

## The model call

One function is the swap point: `waraq/ai.py → generate_deck()`.

* Key: read from `GEMINI_API_KEY` at call time. Never written to disk, never
  printed, never included in an error message.
* Model: `gemini-3.1-flash-lite`, falling back to `gemini-flash-latest` if the
  first one answers 404.
* The model must return the same JSON shape `engine.validate_deck()` accepts.
  If the reply is not valid JSON, is missing slides, or fails validation, Waraq
  discards it and falls back to the template planner. A deck is always produced.
* The prompt asks for the deck in the requested language only, real content,
  and no invented statistics, citations or attributed quotes.
* `WARAQ_GEMINI_BASE` overrides the API base URL. It exists so the call path can
  be tested against a local stub server; leave it unset in normal use.

Each deck records how it was made: `deck["engine"]` is `"ai"` or `"template"`.

---

## The design system

The point of the project: slides that look designed, not filled in.

**Palette** — deep ink `#14161A`, warm paper `#F4EFE6`, burnt orange `#C2542A`
as the single accent. Four themes are variations inside that palette: `paper`
(default), `ink` (dark), `chalk` (lightest), `clay` (warm).

**Type** — two roles per deck. A serif for display (Georgia for Latin, Noto
Naskh Arabic for Arabic) and a sans for body (Calibri / Noto Sans Arabic), on
one scale: 50 / 42 / 36 / 33 / 22 / 19 / 16.5 / 15.5 / 14.5 / 12 / 9.5 / 8.5 pt.

**Frame** — every slide wears the same frame: a colour spine down the reading
edge, a numbered kicker and a page counter above a hairline, the footer hairline
below with the owner and the copyright. That frame is what makes a deck look
like one deck instead of ten unrelated pages.

**Grid** — 13.333 × 7.5 in, 0.9 in margins, so the content column is 11.53 in
wide. Content fills the column between 2.24 and 6.34 in instead of floating in
it. Right-to-left decks mirror the geometry exactly rather than nudging it.

**Layouts** — eight, each with its own composition:

| type | what it looks like |
| --- | --- |
| `title` | full-height colour panel on the trailing edge with wordmark and owner, kicker, large serif title, subtitle, brand line and deck language at the foot |
| `agenda` | numbered rows ruled across the column, a gutter hairline and two columns past five items |
| `section` | inverted page, huge pale numeral, accent rule, serif title, a progress rule showing where the part sits in the deck |
| `bullets` | a card grid: two columns past three items, each card with an accent top bar, a numeral rail and its words set against it, the odd last card spanning the width |
| `two-column` | two full-height panels, caps header over a hairline, one ruled row per point |
| `quote` | surface page, oversized quotation mark, serif quote, accent rule and caps label |
| `stat` | one big accent numeral over a hairline, accent tick, label and note |
| `closing` | inverted page, serif sign-off, full-width accent band with name, copyright and tagline |

Everything is drawn with shapes and type: no clip art, no stock photos, no
images at all. Bullets, rules, cards and numerals are rectangles and text, so a
deck stays crisp at any size and in any language.

**Arabic** — every paragraph carries the RTL flag, right alignment and the
complex-script typeface, so the text stays real Unicode and the reader does the
shaping. Letter-spacing is never applied to Arabic: it breaks the joins.

---

## Files

```
app.py                 local web server (stdlib http.server)
cli.py                 same generator from the terminal
waraq/engine.py        topic -> deck model, validation, template planner
waraq/ai.py            Gemini call, prompt, JSON parsing, fallback
waraq/content.py       every string the template planner writes (3 languages)
waraq/themes.py        brand constants, palette, fonts
waraq/export_pptx.py   deck -> .pptx (the layout engine)
waraq/export_pdf.py    deck -> .pdf (LibreOffice on the same PPTX)
static/index.html      the interface
static/styles.css      shell styling, themes, fonts
static/app.js          chat, calls, slide preview (same geometry as the exporter)
static/i18n.js         interface strings in Arabic, French and English
samples/               three finished decks (ar / fr / en), .pptx and .pdf
```

The preview is not an approximation. `static/app.js` lays each slide out with
the same numbers as `export_pptx.py` (13.333 × 7.5 in, 1 in margins, the same
type sizes), and reads its palette from the server, so what you see in the
browser is what lands in the file.

## The interface

* One chat panel: topic in, deck out, with download links for both files.
* **Interface language** (EN / FR / AR, top right) switches the whole shell and
  sets `lang` and `dir` on the page, so Arabic mirrors the interface itself.
  The switch stays visible and readable in all three settings.
* **Deck language** follows the interface by default and can be set on its own.
* Theme swatches, length (7 / 10 / 12 slides), and a slide-by-slide preview;
  click a slide to enlarge it.
* Footer: `Mohamed Hadji · © 2026 Waraq`.

## Copyright

Every exported slide carries a small footer line, `Mohamed Hadji · © 2026
Waraq`, and the closing slide states the owner, the copyright and the tagline in
full. The `.pptx` document properties carry the same author, copyright and
category.
