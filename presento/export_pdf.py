"""PDF exporter.

The PDF is rendered from the PPTX by LibreOffice, so both files always show
the same layout and the same Arabic shaping. If LibreOffice is not installed
the export fails loudly rather than falling back to a broken PDF.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

_SOFFICE_CANDIDATES = (
    "/usr/bin/soffice",
    "/usr/bin/libreoffice",
    "/usr/local/bin/soffice",
    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
    "C:/Program Files/LibreOffice/program/soffice.exe",
)


def find_soffice() -> str | None:
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return found
    for path in _SOFFICE_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


def build_pdf(pptx_path: str, out_pdf: str, timeout: int = 240) -> str:
    soffice = find_soffice()
    if not soffice:
        raise RuntimeError(
            "LibreOffice not found. Install it (soffice on PATH) to export PDF, "
            "or download the PPTX instead."
        )
    work = tempfile.mkdtemp(prefix="presento-pdf-")
    profile = tempfile.mkdtemp(prefix="presento-lo-profile-")
    try:
        cmd = [
            soffice,
            "--headless",
            "--norestore",
            "--nolockcheck",
            "--nodefault",
            f"-env:UserInstallation=file://{profile}",
            "--convert-to",
            "pdf:impress_pdf_Export",
            "--outdir",
            work,
            os.path.abspath(pptx_path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        produced = os.path.join(
            work, os.path.splitext(os.path.basename(pptx_path))[0] + ".pdf"
        )
        if proc.returncode != 0 or not os.path.exists(produced):
            raise RuntimeError(
                "LibreOffice PDF conversion failed: "
                + (proc.stderr or proc.stdout or "no output").strip()[:400]
            )
        os.makedirs(os.path.dirname(os.path.abspath(out_pdf)) or ".", exist_ok=True)
        shutil.move(produced, out_pdf)
        return out_pdf
    finally:
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(profile, ignore_errors=True)


def build_pdf_from_deck(deck: dict, out_pdf: str) -> str:
    from .export_pptx import build_pptx

    work = tempfile.mkdtemp(prefix="presento-src-")
    try:
        pptx_path = os.path.join(work, "deck.pptx")
        build_pptx(deck, pptx_path)
        return build_pdf(pptx_path, out_pdf)
    finally:
        shutil.rmtree(work, ignore_errors=True)
