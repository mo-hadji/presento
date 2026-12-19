"""PPTX exporter: deck model -> a real .pptx.

The visual system
-----------------
* 13.333 x 7.5 in, 0.9 in margins, so the content column is 11.53 in wide and
  RTL and LTR decks mirror each other exactly.
* Every slide wears the same frame: a colour spine down the reading edge, a
  numbered kicker and a page counter above a hairline, the footer hairline
  below, owner and copyright on it. The frame is what makes a deck look like
  one deck.
* Content fills the frame instead of floating in it: bullets are a card grid,
  a two-column slide is two full-height panels, an agenda is numbered rows
  ruled across the column.
* Two type roles per deck: a serif for display (Georgia / Noto Naskh Arabic)
  and a sans for body (Calibri / Noto Sans Arabic), from one scale:
  50 / 42 / 36 / 33 / 22 / 19 / 16.5 / 15.5 / 14.5 / 12 / 9.5 / 8.5 pt.
* One accent colour per theme: rules, numerals, the card bar, the spine.
* Seven layouts: title, agenda, section, bullets, two-column, quote, stat,
  closing. Shapes are drawn, never imported: no clip art, no images.
* Arabic: paragraph rtl flag, right alignment, mirrored geometry and the
  complex-script font, so the text stays real Unicode and the reader shapes it.
"""

from __future__ import annotations

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from . import themes as T
from .themes import BRAND, COPYRIGHT, FONTS, OWNER, TAGLINE

W, H = 13.333, 7.5
M = 0.9                       # page margin
CW = W - 2 * M                # content column: 11.533
SPINE = 0.12                  # colour spine on the reading edge

KICK_Y = 0.5                  # kicker row
HEAD_RULE_Y = 0.92
TITLE_Y = 1.06
ZONE_TOP = 2.24               # content zone
ZONE_BOT = 6.34
FOOT_RULE_Y = 6.66
FOOT_Y = 6.78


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
        return t[key]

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

    def rect(self, s, x, y, w, h, color, alpha=None, rounded=False):
        kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
        shp = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
        if rounded:
            try:
                shp.adjustments[0] = 0.045
            except Exception:
                pass
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(color)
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

    def text(self, s, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP):
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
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
        marl = spec.get("marl") or 0
        if marl:
            pPr.set("marL", str(int(Inches(marl))))
            pPr.set("indent", str(int(-Inches(marl))))
        if spec.get("space_before"):
            p.space_before = Pt(spec["space_before"])
        if spec.get("space_after"):
            p.space_after = Pt(spec["space_after"])
        if spec.get("line"):
            p.line_spacing = spec["line"]
        if spec.get("bullet"):
            bu_clr = etree.SubElement(pPr, qn("a:buClr"))
            clr = etree.SubElement(bu_clr, qn("a:srgbClr"))
            clr.set("val", spec["bullet"])
            bu_sz = etree.SubElement(pPr, qn("a:buSzPct"))
            bu_sz.set("val", "85000")
            bu_font = etree.SubElement(pPr, qn("a:buFont"))
            bu_font.set("typeface", "Arial")
            bu_char = etree.SubElement(pPr, qn("a:buChar"))
            bu_char.set("char", "•")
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

    # -- furniture ----------------------------------------------------------
    def spine(self, s, inverted=False):
        self.rect(s, 0 if not self.rtl else W - SPINE, 0, SPINE, H,
                  self.col("accent", inverted))

    def footer(self, s, page=None, inverted=False, rule_w=None):
        muted = self.col("muted", inverted)
        self.rect(s, M, FOOT_RULE_Y, rule_w or CW, 0.006, self.col("hairline", inverted))
        line = "%s · %s" % (OWNER, COPYRIGHT)
        # the line is Latin in every language: keep the paragraph LTR so the
        # bidi algorithm cannot move the © to the wrong end of it
        self.text(s, self.mx(M, CW * 0.62), FOOT_Y, CW * 0.62, 0.24, [{
            "runs": [{"text": line, "size": 8.5, "color": muted}],
            "rtl": False,
            "align": PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT}])
        if page:
            x = M if self.rtl else W - M - 1.6
            align = PP_ALIGN.LEFT if self.rtl else PP_ALIGN.RIGHT
            self.text(s, x, FOOT_Y, 1.6, 0.24, [{
                "runs": [{"text": page, "size": 8.5, "color": muted}],
                "align": align, "rtl": False}])

    def page_counter(self, s, page, inverted=False):
        if not page:
            return
        x = M if self.rtl else W - M - 1.6
        align = PP_ALIGN.LEFT if self.rtl else PP_ALIGN.RIGHT
        self.text(s, x, KICK_Y + 0.02, 1.6, 0.24, [{
            "runs": [{"text": page, "size": 9, "color": self.col("muted", inverted)}],
            "align": align, "rtl": False}])

    def head(self, s, kicker, title, inverted=False, title_size=33, title_w=None,
             page=None, rule=True):
        """Kicker row, hairline, title: the top of every content slide."""
        accent = self.col("accent", inverted)
        tw = title_w or CW
        if kicker:
            num, _, label = kicker.partition("·")
            num, label = num.strip(), label.strip()
            if num and label:
                # the numeral gets its own box: inside an RTL paragraph the
                # bidi algorithm would drag it to the other end of the line
                self.text(s, self.mx(M, 0.42), KICK_Y, 0.42, 0.26, [{
                    "runs": [{"text": display_numeral(num), "size": 9.5, "bold": True,
                              "color": accent, "spacing": 160, "rtl": False}],
                    "align": self._reading_align(), "rtl": False}])
                self.text(s, self.mx(M + 0.5, tw - 0.5), KICK_Y, tw - 0.5, 0.26, [{
                    "runs": [{"text": label, "size": 9.5, "color": accent, "bold": True,
                              "caps": True, "spacing": 160}]}])
            else:
                self.text(s, self.mx(M, tw), KICK_Y, tw, 0.26, [{
                    "runs": [{"text": kicker, "size": 9.5, "color": accent, "bold": True,
                              "caps": True, "spacing": 160}]}])
        self.page_counter(s, page, inverted)
        if rule:
            self.rect(s, M, HEAD_RULE_Y, CW, 0.007, self.col("hairline", inverted))
        self.text(s, self.mx(M, tw), TITLE_Y, tw, 1.1, [{
            "runs": [{"text": title, "size": title_size, "font": "serif", "bold": True,
                      "color": self.col("text", inverted)}], "line": 1.02}])

    def card(self, s, x, y, w, h, inverted=False, bar=True):
        self.rect(s, self.mx(x, w), y, w, h, self.col("surface", inverted))
        if bar:
            self.rect(s, self.mx(x, w), y, w, 0.055, self.col("accent", inverted))

    def card_row(self, s, x, y, w, h, num, text, size=16, inverted=False, rail=0.95):
        """A card with its numeral in a rail and the words set against it."""
        self.card(s, x, y, w, h, inverted)
        self.text(s, self.mx(x, rail), y, rail, h, [{
            "runs": [{"text": num, "size": 21, "font": "serif", "bold": True,
                      "color": self.col("accent", inverted), "rtl": False}],
            "align": PP_ALIGN.CENTER, "rtl": False}], anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, self.mx(x + rail, 0.006), y + 0.26, 0.006, h - 0.52,
                  self.col("hairline", inverted))
        tw = w - rail - 0.66
        self.text(s, self.mx(x + rail + 0.34, tw), y, tw, h, [{
            "runs": [{"text": text, "size": size, "color": self.col("text", inverted)}],
            "line": 1.16}], anchor=MSO_ANCHOR.MIDDLE)

    # -- layouts ------------------------------------------------------------
    def slide_title(self, d):
        s = self.new_slide()
        accent = self.theme["accent"]
        text = self.theme["text"]
        panel = 3.9
        # the colour panel sits on the trailing edge, the words on the reading edge
        self.rect(s, W - panel if not self.rtl else 0, 0, panel, H, accent)

        # inside the panel: the wordmark at the top, the owner at the bottom
        px = panel - 0.75 - 1.9
        self.text(s, self.mx(W - panel + 0.75, 1.9), 0.72, 1.9, 0.5, [{
            "runs": [{"text": BRAND, "size": 24, "font": "serif", "bold": True,
                      "color": self.theme["bg"]}]}])
        self.text(s, self.mx(W - panel + 0.75, 1.9), H - 0.98, 1.9, 0.3, [{
            "runs": [{"text": OWNER, "size": 10.5, "bold": True, "caps": True,
                      "spacing": 140, "color": self.theme["bg"]}], "rtl": False}])
        self.text(s, self.mx(W - panel + 0.75, 1.9), H - 0.62, 1.9, 0.3, [{
            "runs": [{"text": COPYRIGHT, "size": 9, "color": self.theme["bg"],
                      "alpha": 80}], "rtl": False}])

        tw = CW - panel - 0.7
        self.rect(s, self.mx(M, 0.09), 0.78, 0.09, 0.09, accent)
        self.text(s, self.mx(M + 0.22, tw), 0.7, tw, 0.3, [{
            "runs": [{"text": d.get("kicker") or BRAND, "size": 10, "color": accent,
                      "bold": True, "caps": True, "spacing": 200}]}])

        n = len(d["title"])
        size = 50 if n <= 30 else (42 if n <= 48 else 36)
        self.text(s, self.mx(M, tw), 1.28, tw, 4.1, [
            {"runs": [{"text": d["title"], "size": size, "font": "serif", "bold": True,
                       "color": text}], "line": 1.0},
            {"runs": [{"text": d["subtitle"], "size": 17, "color": self.theme["muted"]}],
             "space_before": 22}])

        # the bottom strip: the brand line and the deck language, no rule needed
        tag = TAGLINE.get(self.lang, TAGLINE["en"])
        self.text(s, self.mx(M, tw), 5.98, tw, 0.3, [{
            "runs": [{"text": tag, "size": 11, "color": self.theme["muted"]}]}])
        self.text(s, self.mx(M, tw), 5.98, tw, 0.3, [{
            "runs": [{"text": self.deck.get("lang_name") or "", "size": 9, "color": self.theme["muted"],
                      "caps": True, "spacing": 140}],
            "align": PP_ALIGN.RIGHT if not self.rtl else PP_ALIGN.LEFT}])
        self.footer(s, None, rule_w=CW - panel - 0.7)

    def slide_section(self, d):
        s = self.new_slide(inverted=True)
        self.spine(s, True)
        accent = self.col("accent", True)
        number = display_numeral(d.get("number") or "01")
        # the part number as a pale graphic behind the words
        self.text(s, self.mx(M - 0.06, 6.0), 0.72, 6.0, 2.9, [{
            "runs": [{"text": number, "size": 170, "font": "serif", "bold": True,
                      "color": accent, "alpha": 16}], "line": 0.9}])
        self.page_counter(s, d.get("page"), True)
        self.rect(s, M, HEAD_RULE_Y, CW, 0.007, self.col("hairline", True))
        self.rect(s, self.mx(M, 1.3), 3.62, 1.3, 0.05, accent)
        self.text(s, self.mx(M, CW), 3.88, CW, 1.2, [{
            "runs": [{"text": d["title"], "size": 40, "font": "serif", "bold": True,
                      "color": self.col("text", True)}], "line": 1.02}])
        if d.get("subtitle"):
            self.text(s, self.mx(M, CW), 5.18, CW, 0.6, [{
                "runs": [{"text": d["subtitle"], "size": 17,
                          "color": self.col("muted", True)}]}])
        # where this part sits in the deck
        self.rect(s, M, 6.06, CW, 0.006, self.col("hairline", True))
        frac = self._progress(d.get("page"))
        if frac:
            self.rect(s, M, 6.04, max(0.4, CW * frac), 0.05, accent)
        self.footer(s, d.get("page"), inverted=True)

    def slide_bullets(self, d):
        s = self.new_slide()
        self.spine(s)
        self.head(s, d.get("kicker"), d["title"], page=d.get("page"))

        bullets = d["bullets"]
        n = len(bullets)
        cols = 1 if n <= 3 else 2
        rows = -(-n // cols)
        gap = 0.18
        zone = ZONE_BOT - ZONE_TOP
        rh = min(1.7, (zone - gap * (rows - 1)) / max(rows, 1))
        total = rh * rows + gap * (rows - 1)
        top = ZONE_TOP + max(0.0, (zone - total) / 2)
        cw = (CW - gap * (cols - 1)) / cols
        size = 16 if rows <= 2 else 14.5

        for i, b in enumerate(bullets):
            c, r = i % cols, i // cols
            wide = cols == 2 and i == n - 1 and n % 2 == 1
            w = (cw * 2 + gap) if wide else cw
            x = M if wide else M + c * (cw + gap)
            y = top + r * (rh + gap)
            self.card_row(s, x, y, w, rh, "%02d" % (i + 1), b, size=size)
        self.footer(s, d.get("page"))

    def slide_two_column(self, d):
        s = self.new_slide()
        self.spine(s)
        self.head(s, d.get("kicker"), d["title"], page=d.get("page"))
        gap = 0.5
        cw = (CW - gap) / 2
        top, height = ZONE_TOP, ZONE_BOT - ZONE_TOP
        # a hairline down the gutter: the grid stays visible between the panels
        self.rect(s, M + cw + gap / 2, top, 0.006, height, self.theme["hairline"])
        head_h = 0.94
        for i, column in enumerate(d["columns"]):
            x = M + i * (cw + gap)
            self.card(s, x, top, cw, height)
            self.text(s, self.mx(x + 0.42, cw - 0.84), top + 0.36, cw - 0.84, 0.3, [{
                "runs": [{"text": column["header"], "size": 10.5, "color": self.theme["accent"],
                          "bold": True, "caps": True, "spacing": 140}]}])
            self.rect(s, self.mx(x + 0.42, cw - 0.84), top + 0.74, cw - 0.84, 0.006,
                      self.theme["hairline"])
            # every point owns a ruled row, so the panel fills instead of
            # holding a short list in its top third
            rows = column["bullets"]
            rh = (height - head_h - 0.2) / max(len(rows), 1)
            for j, b in enumerate(rows):
                y = top + head_h + j * rh
                self.text(s, self.mx(x + 0.42, cw - 0.84), y, cw - 0.84, rh, [{
                    "runs": [{"text": b, "size": 14.5, "color": self.theme["text"]}],
                    "line": 1.18}], anchor=MSO_ANCHOR.MIDDLE)
                if j < len(rows) - 1:
                    self.rect(s, self.mx(x + 0.42, cw - 0.84), y + rh - 0.006,
                              cw - 0.84, 0.005, self.theme["hairline"])
        self.footer(s, d.get("page"))

    def slide_quote(self, d):
        s = self.new_slide()
        fill = s.background.fill
        fill.solid()
        fill.fore_color.rgb = _rgb(self.theme["surface"])
        accent = self.theme["accent"]
        self.spine(s)
        self.head(s, None, "", page=d.get("page"), rule=False, title_size=1)
        # an oversized quotation mark, then the words
        self.text(s, self.mx(M, 2.2), 1.34, 2.2, 1.6, [{
            "runs": [{"text": "\u201d", "size": 150, "font": "serif", "bold": True,
                      "color": accent, "alpha": 26}], "line": 0.9}])
        size = 34 if len(d["text"]) < 120 else 28
        self.text(s, self.mx(M, CW - 0.6), 2.35, CW - 0.6, 2.9, [{
            "runs": [{"text": d["text"], "size": size, "font": "serif",
                      "color": self.theme["text"]}], "line": 1.14}],
            anchor=MSO_ANCHOR.MIDDLE)
        self.rect(s, self.mx(M, 0.5), 5.42, 0.5, 0.05, accent)
        self.text(s, self.mx(M, CW - 0.6), 5.62, CW - 0.6, 0.3, [{
            "runs": [{"text": d["label"], "size": 10.5, "color": accent, "bold": True,
                      "caps": True, "spacing": 180}]}])
        self.footer(s, d.get("page"))

    def slide_stat(self, d):
        s = self.new_slide()
        self.spine(s)
        self.head(s, d.get("kicker"), d.get("title") or "", page=d.get("page"))
        self.text(s, self.mx(M, 8.4), 1.42, 8.4, 3.0, [{
            "runs": [{"text": d["value"], "size": 140, "font": "serif", "bold": True,
                      "color": self.theme["accent"]}], "line": 0.95}])
        self.rect(s, M, 4.62, CW, 0.008, self.theme["hairline"])
        self.rect(s, self.mx(M, 0.06), 4.9, 0.06, 1.2, self.theme["accent"])
        self.text(s, self.mx(M + 0.28, CW - 0.28), 4.86, CW - 0.28, 0.6, [{
            "runs": [{"text": d["label"], "size": 22, "color": self.theme["text"]}]}])
        if d.get("note"):
            self.text(s, self.mx(M + 0.28, CW * 0.8), 5.5, CW * 0.8, 0.8, [{
                "runs": [{"text": d["note"], "size": 14.5, "color": self.theme["muted"]}],
                "line": 1.2}])
        self.footer(s, d.get("page"))

    def slide_agenda(self, d):
        s = self.new_slide()
        self.spine(s)
        self.head(s, None, d["title"], page=d.get("page"))
        items = d["items"]
        cols = 2 if len(items) > 5 else 1
        per = (len(items) + cols - 1) // cols
        gap = 0.6
        colw = (CW - gap) / 2 if cols == 2 else CW
        if cols == 2:
            self.rect(s, M + colw + gap / 2, ZONE_TOP, 0.006, ZONE_BOT - ZONE_TOP,
                      self.theme["hairline"])
        rowh = (ZONE_BOT - ZONE_TOP) / max(per, 1)
        for i, item in enumerate(items):
            c, r = i // per, i % per
            x = M + c * (colw + gap)
            y = ZONE_TOP + r * rowh
            self.text(s, self.mx(x, 0.5), y, 0.5, rowh, [{
                "runs": [{"text": "%02d" % (i + 1), "size": 12, "font": "serif",
                          "bold": True, "color": self.theme["accent"], "rtl": False}],
                "align": self._reading_align(), "rtl": False}], anchor=MSO_ANCHOR.MIDDLE)
            self.text(s, self.mx(x + 0.52, colw - 0.52), y, colw - 0.52, rowh, [{
                "runs": [{"text": item, "size": 16.5, "color": self.theme["text"]}],
                "line": 1.16}], anchor=MSO_ANCHOR.MIDDLE)
            if r < per - 1:
                self.rect(s, self.mx(x, colw), y + rowh - 0.006, colw, 0.005,
                          self.theme["hairline"])
        self.footer(s, d.get("page"))

    def slide_closing(self, d):
        s = self.new_slide(inverted=True)
        self.spine(s, True)
        text_col = self.col("text", True)
        accent = self.col("accent", True)
        self.rect(s, self.mx(M, 1.4), 1.78, 1.4, 0.05, accent)
        self.text(s, self.mx(M, CW), 2.02, CW, 1.7, [{
            "runs": [{"text": d["title"], "size": 56, "font": "serif", "bold": True,
                      "color": text_col}], "line": 1.0}])
        self.text(s, self.mx(M, CW), 3.72, CW, 0.7, [{
            "runs": [{"text": d["subtitle"], "size": 18, "color": self.col("muted", True)}]}])

        band_y = H - 1.2
        self.rect(s, 0, band_y, W, 1.2, accent)
        band_text = self.theme["bg"]
        # owner and copyright are Latin: LTR paragraphs, aligned to the
        # reading edge of the deck
        band_align = PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT
        self.text(s, self.mx(M, CW * 0.6), band_y + 0.26, CW * 0.6, 0.35, [{
            "runs": [{"text": OWNER, "size": 18, "font": "serif", "bold": True,
                      "color": band_text}], "rtl": False, "align": band_align}])
        self.text(s, self.mx(M, CW * 0.6), band_y + 0.66, CW * 0.6, 0.3, [{
            "runs": [{"text": COPYRIGHT, "size": 9.5, "color": band_text, "alpha": 82}],
            "rtl": False, "align": band_align}])
        tagline = TAGLINE.get(self.lang, TAGLINE["en"])
        tx = W - M - 4.2 if not self.rtl else M
        self.text(s, tx, band_y + 0.46, 4.2, 0.3, [{
            "runs": [{"text": tagline, "size": 11, "color": band_text, "alpha": 82}],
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
