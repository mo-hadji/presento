# What the machine needs

Tested on Ubuntu 22.04 with Python 3.10.12. Nothing here talks to the network.

## Python

- Python **3.10+** (uses `str | None` type syntax and `dict` generics).
- `pip install -r requirements.txt` — pins the versions this build was tested with:

```
python-pptx==1.0.2
lxml==6.2.1
Pillow==12.3.0
```

`lxml` and `Pillow` come in with python-pptx anyway; they are pinned so a
reinstall reproduces the same files. No web framework: the server is Python's
own `http.server`.

## LibreOffice (required for PDF export only)

The PDF is rendered from the generated PPTX, so both files always match.

- Needs `soffice` on `PATH`, or at one of:
  `/usr/bin/soffice`, `/usr/bin/libreoffice`, `/usr/local/bin/soffice`,
  `/Applications/LibreOffice.app/Contents/MacOS/soffice`,
  `C:/Program Files/LibreOffice/program/soffice.exe`
- Ubuntu/Debian: `sudo apt install libreoffice-impress`
- macOS: `brew install --cask libreoffice`
- Without it the PPTX export still works; the PDF button returns a clear error
  instead of writing a broken file.

## Fonts with Arabic glyphs

The PPTX sets the complex-script font to **Noto Sans Arabic**, and the PDF is
rendered by LibreOffice on the same machine, so the machine doing the export
must have an Arabic-capable font installed or Arabic will show as boxes in the
PDF (PowerPoint/Google Slides substitute on the reader's side, LibreOffice here
needs a real font).

- Ubuntu/Debian: `sudo apt install fonts-noto-core` (or `fonts-noto`)
  → `/usr/share/fonts/truetype/noto/NotoSansArabic-*.ttf`
- macOS: Noto Sans Arabic is a free download from Google Fonts
- Any Arabic-capable family works; change `FONT_ARABIC` in
  `presento/export_pptx.py` if you standardise on a different one (Arial is the
  most portable choice for the reader's machine).

Check what is installed: `fc-list | grep -i arabic`

## Optional, for checking output by hand

- `poppler-utils` (`pdftoppm`, `pdfinfo`) to render PDF pages to PNG.
- `unzip -t deck.pptx` to confirm the package is intact.

## Disk / CPU

Each export is built in memory and a temp directory, then discarded: no
database, no uploads, no state. A 10-slide deck is ~43 KB PPTX / ~55 KB PDF and
takes well under a second (PPTX) or about 2 seconds (PDF, LibreOffice start-up).
