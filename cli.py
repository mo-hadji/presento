#!/usr/bin/env python3
"""Command line: build a deck without the web UI.

    python3 cli.py "الطاقة المتجددة في المغرب" --lang ar --theme sand --pdf
"""

from __future__ import annotations

import argparse
import os

from presento import engine, themes
from presento.export_pdf import build_pdf_from_deck
from presento.export_pptx import build_pptx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("topic")
    ap.add_argument("--lang", default="auto", choices=["auto", "ar", "fr", "en"])
    ap.add_argument("--theme", default=themes.DEFAULT_THEME, choices=list(themes.THEMES))
    ap.add_argument("--length", default="standard", choices=list(engine.LENGTHS))
    ap.add_argument("--out", default=None, help="output path without extension")
    ap.add_argument("--pdf", action="store_true", help="also write a PDF")
    ap.add_argument("--json", action="store_true", help="print the deck model")
    args = ap.parse_args()

    deck = engine.build_deck(args.topic, lang=args.lang, theme=args.theme, length=args.length)
    out = args.out or os.path.join("samples", engine.slug(deck["title"]))
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)

    if args.json:
        import json
        print(json.dumps(deck, ensure_ascii=False, indent=2))

    pptx_path = build_pptx(deck, out + ".pptx")
    print("lang=%s dir=%s category=%s slides=%d" % (
        deck["lang"], deck["dir"], deck.get("category"), len(deck["slides"])))
    print("pptx:", pptx_path)
    if args.pdf:
        print("pdf: ", build_pdf_from_deck(deck, out + ".pdf"))


if __name__ == "__main__":
    main()
