# What the machine needs

Waraq is a local Python app. Nothing is uploaded anywhere except the single
model call, and only when `GEMINI_API_KEY` is set.

## Required

| | Why | Check |
| --- | --- | --- |
| Python 3.10 or newer | the app, the exporter, the CLI | `python3 --version` |
| `python-pptx==1.0.2`, `lxml==6.2.1`, `Pillow==12.3.0` | writing the `.pptx` | `pip install -r requirements.txt` |

That is enough for the interface and for `.pptx` export.

## For PDF export

| | Why | Check |
| --- | --- | --- |
| LibreOffice (any recent version) | the PDF is rendered from the PPTX by `soffice --headless`, so both files always match | `soffice --version` |

If LibreOffice is missing, PDF export fails with a clear message and the PPTX
still downloads. Nothing is silently degraded.

## For Arabic

| | Why | Check |
| --- | --- | --- |
| Noto Naskh Arabic | Arabic headings | `fc-list \| grep -i naskh` |
| Noto Sans Arabic | Arabic body text | `fc-list \| grep -i "sans arabic"` |

On Debian/Ubuntu: `sudo apt install fonts-noto-core fonts-noto-naskh-arabic` (or
`fonts-noto` for the full set). macOS and Windows ship Arabic fonts, but Naskh
gives the editorial look the design is built around; the exporter names the font
and the reader substitutes if it is absent.

Latin decks use Georgia (display) and Calibri (body). Both are standard on
macOS and Windows; on Linux LibreOffice substitutes metric-compatible faces
(DejaVu, Carlito), which keep the layout.

## Optional

* **`GEMINI_API_KEY`** in the environment — turns on model-written content.
  Without it the app plans decks from templates. The key is never stored in a
  file in this project.
* A browser with container query support (Chrome/Edge 105+, Safari 16+, Firefox
  110+) for the slide preview. The exported files do not depend on it.

## Fonts in the interface

`static/fonts/` holds four web fonts served with the app: Fraunces (the
wordmark and headings), Inter (interface text), Noto Naskh Arabic and Noto Sans
Arabic. They ship with the project, so the interface looks the same offline.

All four are licensed under the SIL Open Font License 1.1.
