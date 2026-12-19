"""PPTX exporter: deck model -> a real .pptx.

The visual system
-----------------
* 13.333 x 7.5 in. The words live in a text column on the reading edge; a navy
  illustration panel runs full-bleed down the trailing edge. In Arabic the
  panel moves to the left and the column mirrors to the right, exactly.
* The panel carries one flat vector illustration per slide (unDraw, recoloured
  to the Waraq palette at build time) and the wordmark. One picture per slide,
  always, so a slide never renders as bare text.
* Every slide wears the same top row: a navy pill with an icon and the kicker,
  and a page chip on the other side of the column. The footer hairline carries
  the owner and the copyright.
* Cards are rounded, filled with the card colour and outlined with a hairline;
  numbers sit in accent discs. Pills, chips and discs are the only decoration.
* Two type roles: a serif for display (Georgia / Noto Naskh Arabic) and a sans
  for body (Calibri / Noto Sans Arabic), from one scale.
* Eight layouts: title, agenda, section, bullets, two-column, quote, stat,
  closing. Illustrations are images, cards are shapes, so PowerPoint and
  LibreOffice both open the file looking like the preview.
* Arabic: paragraph rtl flag, right alignment, mirrored geometry and the
  complex-script font, so the text stays real Unicode and the reader shapes it.
"""

from __future__ import annotations

import os

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from . import art
from . import themes as T
from .themes import BRAND, COPYRIGHT, FONTS, OWNER, TAGLINE

W, H = 13.333, 7.5
M = 0.72                      # text margin
PANEL = 3.9                   # illustration panel, full-bleed trailing edge
GUT = 0.55                    # gap between the panel and the words
CW = W - 2 * M - PANEL - GUT  # text column: 7.443

PILL_H = 0.36
HEAD_Y = 0.54                 # pill / chip row
TITLE_Y = 1.10
ZONE_TOP = 2.34               # content zone
ZONE_BOT = 6.28
FOOT_RULE_Y = 6.72
FOOT_Y = 6.84

PANEL_TITLE = 5.2             # the title slide's panel is wider


def _rgb(hexstr: str) -> RGBColor:
    return RGBColor.from_string(hexstr)


_AR_DIGITS = str.maketrans("\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669",
                           "0123456789")


def display_numeral(value) -> str:
    """Big numerals are graphic elements, not prose.

    At 96-170 pt the Arabic-Indic shapes (a dot and a stroke) read as noise, so
    display numerals use ASCII digits in every language. Body text keeps
    whatever digits the content gives it.
    """
    v = str(value or "").strip().translate(_AR_DIGITS)
    return v.zfill(2) if v.isdigit() else v


def _add_alpha(fill_parent, pct: float):
    """Append <a:alpha> to the srgbClr of a solid fill (pct 0-100)."""
    solid = fill_parent.find(qn("a:solidFill"))
    if solid is None:
        return
    srgb = solid.find(qn("a:srgbClr"))
    if srgb is None:
        return
    alpha = etree.SubElement(srgb, qn("a:alpha"))
    alpha.set("val", str(int(pct * 1000)))


def _text_w(text: str, size: float, spacing: int = 0) -> float:
    """Rough width of a short run in inches, for pills and chips.

    Arabic and French runs are wider per character than an English word at the
    same size, and a pill that clips its own label looks broken, so the
    estimate leans generous.
    """
    text = str(text or "")
    wide = any("\u0600" <= ch <= "\u06ff" for ch in text) or any(ch in "àâçéèêëîïôûùüÿœæ" for ch in text)
    per = (0.0080 if wide else 0.0072) * size + (spacing / 100.0) * 0.011
    return max(0.34, len(text) * per)


class DeckRenderer:
    def __init__(self, prs, deck):
        self.prs = prs
        self.deck = deck
        self.theme = T.get(deck.get("theme"))
        self.lang = deck.get("lang", "en")
        self.rtl = deck.get("dir") == "rtl"
        role = FONTS["ar"] if self.lang == "ar" else FONTS["latin"]
        self.cs_serif = role["serif"]
        self.cs_sans = role["sans"]
        self.latin_serif = FONTS["latin"]["serif"]
        self.latin_sans = FONTS["latin"]["sans"]
        self.locale = {"ar": "ar-SA", "fr": "fr-FR", "en": "en-US"}[self.lang]

    # -- palette ------------------------------------------------------------
    def col(self, key, inverted=False):
        t = self.theme
        if inverted:
            return t.get("invert_" + key, t.get(key))
        return t.get(key)

    # -- geometry -----------------------------------------------------------
    def mx(self, x, w):
        """Mirror a left-based x for right-to-left decks."""
        return W - x - w if self.rtl else x

    def _reading_align(self):
        return PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT

    # -- primitives ---------------------------------------------------------
    def new_slide(self, inverted=False):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        fill = s.background.fill
        fill.solid()
        fill.fore_color.rgb = _rgb(self.col("bg", inverted))
        return s

    def rect(self, s, x, y, w, h, color, alpha=None, rounded=False, radius=0.12,
             line=None, line_w=0.75):
        x = self.mx(x, w)
        kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
        shp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
        if rounded:
            try:
                shp.adjustments[0] = min(0.5, radius / max(min(w, h), 0.01))
            except Exception:
                pass
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(color)
        if line:
            shp.line.color.rgb = _rgb(line)
            shp.line.width = Pt(line_w)
        else:
            shp.line.fill.background()
        shp.shadow.inherit = False
        # drop the theme shape style: it carries an effect reference that
        # LibreOffice renders as a drop shadow even with an empty effectLst
        style = shp._element.find(qn("p:style"))
        if style is not None:
            shp._element.remove(style)
        if alpha is not None:
            _add_alpha(shp._element.spPr, alpha)
        return shp

    def disc(self, s, x, y, d, color, alpha=None):
        x = self.mx(x, d)
        shp = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(d), Inches(d))
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(color)
        shp.line.fill.background()
        shp.shadow.inherit = False
        style = shp._element.find(qn("p:style"))
        if style is not None:
            shp._element.remove(style)
        if alpha is not None:
            _add_alpha(shp._element.spPr, alpha)
        return shp

    def picture(self, s, path, x, y, w, h, align="center"):
        """Place an image inside a box, keeping its proportions."""
        try:
            iw, ih = Image.open(path).size
        except Exception:
            return None
        if not iw or not ih:
            return None
        scale = min(w / iw, h / ih)
        pw, ph = iw * scale, ih * scale
        px = x + (w - pw) / 2 if align == "center" else x
        py = y + (h - ph) / 2
        return s.shapes.add_picture(path, Inches(self.mx(px, pw)), Inches(py),
                                    Inches(pw), Inches(ph))

    def text(self, s, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, wrap=True):
        box = s.shapes.add_textbox(Inches(self.mx(x, w)), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = wrap
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        for i, spec in enumerate(paras):
            self._para(tf, i == 0, spec)
        return box

    def _para(self, tf, first, spec):
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        rtl = spec.get("rtl", self.rtl)
        align = spec.get("align")
        if align is None:
            align = PP_ALIGN.RIGHT if rtl else PP_ALIGN.LEFT
        p.alignment = align
        pPr = p._p.get_or_add_pPr()
        if rtl:
            pPr.set("rtl", "1")
        if spec.get("space_before"):
            p.space_before = Pt(spec["space_before"])
        if spec.get("space_after"):
            p.space_after = Pt(spec["space_after"])
        if spec.get("line"):
            p.line_spacing = spec["line"]
        for run_spec in spec["runs"]:
            self._run(p, run_spec)
        return p

    def _run(self, p, r):
        run = p.add_run()
        run.text = r["text"]
        role = r.get("font", "sans")
        f = run.font
        f.size = Pt(r.get("size", 18))
        f.bold = bool(r.get("bold"))
        f.name = self.latin_serif if role == "serif" else self.latin_sans
        f.color.rgb = _rgb(r.get("color", self.theme["text"]))
        rPr = run._r.get_or_add_rPr()
        rPr.set("lang", self.locale)
        if r.get("caps") and not self.rtl:
            rPr.set("cap", "all")
        if r.get("spacing") and not self.rtl:      # letter-spacing breaks Arabic joining
            rPr.set("spc", str(int(r["spacing"])))
        cs = rPr.find(qn("a:cs"))
        if cs is None:
            cs = etree.SubElement(rPr, qn("a:cs"))
        cs.set("typeface", self.cs_serif if role == "serif" else self.cs_sans)
        if r.get("alpha") is not None:
            _add_alpha(rPr, r["alpha"])
        return run

    # -- the illustration panel --------------------------------------------
    def panel(self, s, slide, inverted=False, width=None, show_brand=True,
              art_top=1.62, art_h=3.55, inset=0.62):
        """The navy panel down the trailing edge, with its illustration."""
        p = width or PANEL
        px = W - p
        self.rect(s, px, 0, p, H, self.col("panel", inverted))
        # a soft accent disc bleeding off the bottom corner: depth, not noise
        d = 3.6
        self.disc(s, px + p - d * 0.62, H - d * 0.55, d,
                  self.col("accent", inverted), alpha=13)
        slug = art.svg_name(slide.get("art") or "")
        if slug:
            self.picture(s, art.png_path(slug), px + inset, art_top,
                         p - 2 * inset, art_h)
        if show_brand:
            self.text(s, px + inset, 0.46, 2.2, 0.3, [{
                "runs": [{"text": BRAND, "size": 13, "font": "serif", "bold": True,
                          "color": self.col("on_panel", inverted)}],
                "rtl": False, "align": self._reading_align()}])
            self.rect(s, px + inset, 0.84, 0.34, 0.045,
                      self.col("accent", inverted))
        return px

    # -- furniture ----------------------------------------------------------
    def pill(self, s, x, y, label, icon=None, inverted=False, size=9, h=PILL_H,
             fill=None, fg=None, spacing=130):
        """A navy pill with an icon and the kicker, on the reading edge."""
        tw = _text_w(label, size, spacing)
        lead = 0.5 if icon else 0.26
        w = tw + lead + 0.26
        fill = fill or self.col("navy", inverted)
        fg = fg or self.col("on_panel", inverted)
        self.rect(s, x, y, w, h, fill, rounded=True, radius=h / 2)
        if icon:
            self.picture(s, art.icon_path(icon), x + 0.21, y + (h - 0.19) / 2, 0.19, 0.19)
        self.text(s, x + lead, y, w - lead - 0.22, h, [{
            "runs": [{"text": label, "size": size, "bold": True, "color": fg,
                      "caps": True, "spacing": spacing}],
            "align": self._reading_align()}], anchor=MSO_ANCHOR.MIDDLE, wrap=False)
        return w

    def chip(self, s, page, inverted=False):
        """The page counter, in its own soft pill."""
        if not page:
            return
        w, h = 1.02, PILL_H
        x = M + CW - w
        self.rect(s, x, HEAD_Y, w, h, self.col("tint", inverted),
                  rounded=True, radius=h / 2)
        self.text(s, x, HEAD_Y, w, h, [{
            "runs": [{"text": str(page), "size": 8.5, "bold": True,
                      "color": self.col("navy", inverted), "spacing": 60}],
            "align": PP_ALIGN.CENTER, "rtl": False}], anchor=MSO_ANCHOR.MIDDLE)

    def footer(self, s, page=None, inverted=False, rule_w=None):
        muted = self.col("muted", inverted)
        self.rect(s, M, FOOT_RULE_Y, rule_w or CW, 0.006, self.col("hairline", inverted))
        line = "%s · %s" % (OWNER, COPYRIGHT)
        # the line is Latin in every language: keep the paragraph LTR so the
        # bidi algorithm cannot move the © to the wrong end of it
        self.text(s, M, FOOT_Y, CW * 0.72, 0.22, [{
            "runs": [{"text": line, "size": 8, "color": muted}],
            "rtl": False,
            "align": PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT}])

    def head(self, s, kicker, title, inverted=False, title_size=30, page=None,
             title_w=None, icon=None, rule=False):
        """Pill, chip, title: the top of every content slide."""
        tw = title_w or CW
        if kicker:
            self.pill(s, M, HEAD_Y, str(kicker), icon=icon, inverted=inverted)
        self.chip(s, page, inverted)
        n = len(title or "")
        size = title_size if n <= 52 else max(21, title_size - 3)
        self.text(s, M, TITLE_Y, tw, 1.1, [{
            "runs": [{"text": title, "size": size, "font": "serif", "bold": True,
                      "color": self.col("text", inverted)}], "line": 1.04}])
        if rule:
            self.rect(s, M, TITLE_Y + 1.02, 0.62, 0.045,
                      self.col("accent", inverted))

    def card(self, s, x, y, w, h, inverted=False):
        self.rect(s, x, y, w, h, self.col("card", inverted), rounded=True,
                  radius=0.14, line=self.col("hairline", inverted), line_w=0.9)

    def num_disc(self, s, x, y, d, text, inverted=False, size=12.5):
        self.disc(s, x, y, d, self.col("accent", inverted))
        self.text(s, x, y, d, d, [{
            "runs": [{"text": text, "size": size, "font": "serif", "bold": True,
                      "color": self.col("on_panel", inverted), "rtl": False}],
            "align": PP_ALIGN.CENTER, "rtl": False}], anchor=MSO_ANCHOR.MIDDLE)

    def icon_disc(self, s, x, y, d, icon, inverted=False):
        self.disc(s, x, y, d, self.col("navy", inverted))
        self.picture(s, art.icon_path(icon), x + d * 0.27, y + d * 0.27,
                     d * 0.46, d * 0.46)

    # -- layouts ------------------------------------------------------------
    def slide_title(self, d):
        s = self.new_slide()
        accent = self.theme["accent"]
        text = self.theme["text"]
        p = PANEL_TITLE
        self.panel(s, d, width=p, show_brand=True, art_top=1.42, art_h=4.0, inset=0.72)
        self.text(s, W - p + 0.72, H - 0.92, 2.4, 0.26, [{
            "runs": [{"text": OWNER, "size": 9.5, "bold": True, "caps": True,
                      "spacing": 150, "color": self.col("on_panel")}],
            "rtl": False, "align": self._reading_align()}])
        self.text(s, W - p + 0.72, H - 0.62, 2.4, 0.26, [{
            "runs": [{"text": COPYRIGHT, "size": 8.5,
                      "color": self.col("on_panel"), "alpha": 72}],
            "rtl": False, "align": self._reading_align()}])

        tw = W - p - M - 0.62
        self.pill(s, M, 1.16, d.get("kicker") or BRAND, icon=d.get("icon"),
                  size=9.5, spacing=180)
        n = len(d["title"])
        size = 46 if n <= 32 else (38 if n <= 52 else 32)
        self.text(s, M, 1.86, tw, 2.9, [
            {"runs": [{"text": d["title"], "size": size, "font": "serif", "bold": True,
                       "color": text}], "line": 1.02},
            {"runs": [{"text": d["subtitle"], "size": 16.5, "color": self.theme["muted"]}],
             "space_before": 18, "line": 1.2}])
        tag = TAGLINE.get(self.lang, TAGLINE["en"])
        self.rect(s, M, 5.72, 0.5, 0.045, accent)
        self.text(s, M, 5.92, tw, 0.3, [{
            "runs": [{"text": tag, "size": 11, "color": self.theme["muted"]}]}])
        self.text(s, M, 5.92, tw, 0.3, [{
            "runs": [{"text": self.deck.get("lang_name") or "", "size": 8.5,
                      "color": self.theme["muted"], "caps": True, "spacing": 150}],
            "align": PP_ALIGN.RIGHT if not self.rtl else PP_ALIGN.LEFT}])
        self.footer(s, None, rule_w=tw)

    def slide_section(self, d):
        s = self.new_slide(inverted=True)
        self.panel(s, d, inverted=True, art_top=1.9, art_h=3.2, inset=0.55)
        accent = self.col("accent", True)
        number = display_numeral(d.get("number") or "01")
        self.pill(s, M, HEAD_Y, (d.get("kicker") or "").strip() or BRAND,
                  icon="layers", inverted=True, fill=accent, fg=self.col("on_panel", True))
        self.chip(s, d.get("page"), True)
        # the part number as a pale graphic behind the words
        self.text(s, M - 0.04, 1.16, 3.4, 2.4, [{
            "runs": [{"text": number, "size": 132, "font": "serif", "bold": True,
                      "color": accent, "alpha": 18}], "line": 0.9}])
        self.rect(s, M, 3.62, 0.9, 0.05, accent)
        self.text(s, M, 3.86, CW, 1.4, [{
            "runs": [{"text": d["title"], "size": 36, "font": "serif", "bold": True,
                      "color": self.col("text", True)}], "line": 1.04}])
        if d.get("subtitle"):
            self.text(s, M, 5.2, CW * 0.92, 0.7, [{
                "runs": [{"text": d["subtitle"], "size": 15,
                          "color": self.col("muted", True)}], "line": 1.2}])
        # where this part sits in the deck
        self.rect(s, M, 6.24, CW, 0.006, self.col("hairline", True))
        frac = self._progress(d.get("page"))
        if frac:
            self.rect(s, M, 6.22, max(0.4, CW * frac), 0.05, accent)
        self.footer(s, d.get("page"), inverted=True)

    def slide_bullets(self, d):
        s = self.new_slide()
        self.panel(s, d)
        self.head(s, d.get("kicker"), d["title"], page=d.get("page"),
                  icon=d.get("icon"))

        bullets = d["bullets"]
        n = len(bullets)
        cols = 1 if n <= 3 else 2
        rows = -(-n // cols)
        gap = 0.2
        zone = ZONE_BOT - ZONE_TOP
        rh = min(1.18, (zone - gap * (rows - 1)) / max(rows, 1))
        total = rh * rows + gap * (rows - 1)
        top = ZONE_TOP + max(0.0, (zone - total) / 2)
        cw = (CW - gap * (cols - 1)) / cols
        size = 15 if cols == 1 else 12.5
        if rows >= 4:
            size = 12

        for i, b in enumerate(bullets):
            c, r = i % cols, i // cols
            wide = cols == 2 and i == n - 1 and n % 2 == 1
            w = (cw * 2 + gap) if wide else cw
            x = M if wide else M + c * (cw + gap)
            y = top + r * (rh + gap)
            self.card(s, x, y, w, rh)
            dd = 0.46
            self.num_disc(s, x + 0.26, y + (rh - dd) / 2, dd, "%02d" % (i + 1))
            tx = x + 0.26 + dd + 0.22
            self.text(s, tx, y, w - (tx - x) - 0.28, rh, [{
                "runs": [{"text": b, "size": size, "color": self.theme["text"]}],
                "line": 1.18}], anchor=MSO_ANCHOR.MIDDLE)
        self.footer(s, d.get("page"))

    def slide_two_column(self, d):
        s = self.new_slide()
        self.panel(s, d)
        self.head(s, d.get("kicker"), d["title"], page=d.get("page"),
                  icon=d.get("icon"))
        gap = 0.24
        cw = (CW - gap) / 2
        top, height = ZONE_TOP, ZONE_BOT - ZONE_TOP
        head_h = 0.92
        for i, column in enumerate(d["columns"]):
            x = M + i * (cw + gap)
            self.card(s, x, top, cw, height)
            self.icon_disc(s, x + 0.3, top + 0.32, 0.42,
                           d.get("icon") if i == 0 else "sparkles")
            self.text(s, x + 0.86, top + 0.34, cw - 1.1, 0.4, [{
                "runs": [{"text": column["header"], "size": 10, "color": self.theme["navy"],
                          "bold": True, "caps": True, "spacing": 120}]}],
                anchor=MSO_ANCHOR.MIDDLE)
            self.rect(s, x + 0.3, top + 0.88, cw - 0.6, 0.006,
                      self.theme["hairline"])
            # every point owns a ruled row, so the panel fills instead of
            # holding a short list in its top third
            rows = column["bullets"]
            rh = (height - head_h - 0.18) / max(len(rows), 1)
            for j, b in enumerate(rows):
                y = top + head_h + j * rh
                self.text(s, x + 0.3, y, cw - 0.6, rh, [{
                    "runs": [{"text": b, "size": 12.5, "color": self.theme["text"]}],
                    "line": 1.18}], anchor=MSO_ANCHOR.MIDDLE)
                if j < len(rows) - 1:
                    self.rect(s, x + 0.3, y + rh - 0.006,
                              cw - 0.6, 0.005, self.theme["hairline"])
        self.footer(s, d.get("page"))

    def slide_quote(self, d):
        s = self.new_slide()
        self.panel(s, d)
        accent = self.theme["accent"]
        self.chip(s, d.get("page"))
        # an oversized quotation mark, then the words
        self.text(s, M, 1.24, 2.0, 1.5, [{
            "runs": [{"text": "\u201d", "size": 130, "font": "serif", "bold": True,
                      "color": accent, "alpha": 26}], "line": 0.9}])
        size = 28 if len(d["text"]) < 130 else 24
        self.text(s, M, 2.28, CW, 3.0, [{
            "runs": [{"text": d["text"], "size": size, "font": "serif",
                      "color": self.theme["text"]}], "line": 1.16}],
            anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, M, 5.5, 0.5, 0.045, accent)
        self.text(s, M, 5.7, CW, 0.3, [{
            "runs": [{"text": d["label"], "size": 10, "color": accent, "bold": True,
                      "caps": True, "spacing": 170}]}])
        self.footer(s, d.get("page"))

    def slide_stat(self, d):
        s = self.new_slide()
        self.panel(s, d)
        self.head(s, d.get("kicker"), d.get("title") or "", page=d.get("page"),
                  icon=d.get("icon"))
        n = len(str(d["value"]))
        size = 104 if n <= 6 else (78 if n <= 9 else 62)
        self.text(s, M, 1.5, CW, 2.2, [{
            "runs": [{"text": d["value"], "size": size, "font": "serif", "bold": True,
                      "color": self.theme["accent"]}], "line": 0.95}])
        self.rect(s, M, 3.94, CW, 0.008, self.theme["hairline"])
        self.rect(s, M, 4.24, 0.06, 1.0, self.theme["accent"])
        self.text(s, M + 0.3, 4.2, CW - 0.3, 0.6, [{
            "runs": [{"text": d["label"], "size": 20, "color": self.theme["text"]}],
            "line": 1.1}])
        if d.get("note"):
            self.text(s, M + 0.3, 4.9, CW * 0.82, 0.9, [{
                "runs": [{"text": d["note"], "size": 13, "color": self.theme["muted"]}],
                "line": 1.22}])
        self.footer(s, d.get("page"))

    def slide_agenda(self, d):
        s = self.new_slide()
        self.panel(s, d)
        self.head(s, None, d["title"], page=d.get("page"), icon=d.get("icon"))
        items = d["items"]
        cols = 2 if len(items) > 5 else 1
        per = (len(items) + cols - 1) // cols
        gap = 0.4
        colw = (CW - gap) / 2 if cols == 2 else CW
        rowh = (ZONE_BOT - ZONE_TOP) / max(per, 1)
        for i, item in enumerate(items):
            c, r = i // per, i % per
            x = M + c * (colw + gap)
            y = ZONE_TOP + r * rowh
            self.num_disc(s, x, y + (rowh - 0.4) / 2, 0.4, "%02d" % (i + 1), size=11)
            self.text(s, x + 0.56, y, colw - 0.56, rowh, [{
                "runs": [{"text": item, "size": 15, "color": self.theme["text"]}],
                "line": 1.16}], anchor=MSO_ANCHOR.MIDDLE)
            if r < per - 1:
                self.rect(s, x + 0.56, y + rowh - 0.006,
                          colw - 0.56, 0.005, self.theme["hairline"])
        self.footer(s, d.get("page"))

    def slide_closing(self, d):
        s = self.new_slide(inverted=True)
        self.panel(s, d, inverted=True, art_top=1.7, art_h=3.4)
        text_col = self.col("text", True)
        accent = self.col("accent", True)
        self.pill(s, M, 1.3, d.get("kicker") or TAGLINE.get(self.lang, ""),
                  icon="sparkles", inverted=True, fill=accent,
                  fg=self.col("on_panel", True))
        self.text(s, M, 1.98, CW, 2.2, [{
            "runs": [{"text": d["title"], "size": 48, "font": "serif", "bold": True,
                      "color": text_col}], "line": 1.02}])
        self.text(s, M, 4.14, CW * 0.94, 0.8, [{
            "runs": [{"text": d["subtitle"], "size": 16,
                      "color": self.col("muted", True)}], "line": 1.2}])

        band_y = H - 1.16
        self.rect(s, 0, band_y, W, 1.16, accent)
        band_text = self.theme["bg"] if not self.theme.get("invert_bg") else self.col("bg", True)
        band_align = PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT
        self.text(s, M, band_y + 0.24, CW * 0.6, 0.34, [{
            "runs": [{"text": OWNER, "size": 17, "font": "serif", "bold": True,
                      "color": band_text}], "rtl": False, "align": band_align}])
        self.text(s, M, band_y + 0.62, CW * 0.6, 0.26, [{
            "runs": [{"text": COPYRIGHT, "size": 9, "color": band_text, "alpha": 84}],
            "rtl": False, "align": band_align}])
        tagline = TAGLINE.get(self.lang, TAGLINE["en"])
        tx = W - M - 4.2 if not self.rtl else M
        self.text(s, tx, band_y + 0.44, 4.2, 0.3, [{
            "runs": [{"text": tagline, "size": 11, "color": band_text, "alpha": 84}],
            "align": PP_ALIGN.RIGHT if not self.rtl else PP_ALIGN.LEFT}])

    # -- helpers ------------------------------------------------------------
    @staticmethod
    def _progress(page):
        """'3 / 10' -> 0.3, for the section progress rule."""
        try:
            i, total = [int(p.strip()) for p in str(page).split("/")]
        except Exception:
            return None
        return (i / total) if total else None

    # -- driver -------------------------------------------------------------
    def render(self):
        handlers = {
            "title": self.slide_title,
            "agenda": self.slide_agenda,
            "section": self.slide_section,
            "bullets": self.slide_bullets,
            "two-column": self.slide_two_column,
            "quote": self.slide_quote,
            "stat": self.slide_stat,
            "closing": self.slide_closing,
        }
        for data in self.deck["slides"]:
            handlers[data["type"]](data)


def build_pptx(deck: dict, out_path: str) -> str:
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    DeckRenderer(prs, deck).render()

    cp = prs.core_properties
    cp.title = deck.get("title", "Presentation")
    cp.author = OWNER
    cp.subject = deck.get("topic", "")
    cp.comments = COPYRIGHT
    cp.category = BRAND
    prs.save(out_path)
    return out_path
