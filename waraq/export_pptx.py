"""PPTX exporter: deck model -> a real .pptx.

The visual system
-----------------
* 13.333 x 7.5 in, every element placed by hand on a 1 inch margin grid, so
  RTL and LTR decks mirror each other exactly.
* Two type roles per deck: a serif for display (Georgia / Noto Naskh Arabic)
  and a sans for body (Calibri / Noto Sans Arabic), sizes from one scale:
  58 / 50 / 42 / 34 / 32 / 24 / 20 / 18 / 15.5 / 11 / 10.5 / 8.5 pt.
* One accent colour per theme, used for rules, markers, the section numeral
  and the closing band. Everything else is ink, paper, surface and hairline.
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
M = 1.0
CW = W - 2 * M
FOOT_RULE_Y = 6.78
FOOT_Y = 6.86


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
    def footer(self, s, page=None, inverted=False):
        muted = self.col("muted", inverted)
        self.rect(s, M, FOOT_RULE_Y, CW, 0.006, self.col("hairline", inverted))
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

    def header(self, s, kicker, title, inverted=False, title_size=32, width=None):
        accent = self.col("accent", inverted)
        tw = width or CW
        if kicker:
            self.text(s, self.mx(M, tw), 0.85, tw, 0.28, [{
                "runs": [{"text": kicker, "size": 10.5, "color": accent, "bold": True,
                          "caps": True, "spacing": 160}]}])
        self.text(s, self.mx(M, tw), 1.16, tw, 1.35, [{
            "runs": [{"text": title, "size": title_size, "font": "serif", "bold": True,
                      "color": self.col("text", inverted)}], "line": 1.04}])
        self.rect(s, M, 2.62, CW, 0.008, self.col("hairline", inverted))

    # -- layouts ------------------------------------------------------------
    def slide_title(self, d):
        s = self.new_slide()
        accent = self.theme["accent"]
        text = self.theme["text"]
        self.rect(s, 0 if not self.rtl else W - 0.24, 0, 0.24, H, accent)

        mark_x = M if not self.rtl else W - M - 0.09
        self.rect(s, mark_x, 0.88, 0.09, 0.09, accent)
        self.text(s, self.mx(M + 0.22, 4.0), 0.8, 4.0, 0.3, [{
            "runs": [{"text": BRAND, "size": 12.5, "font": "serif", "bold": True,
                      "color": text, "spacing": 60}]}])

        self.text(s, self.mx(M, CW), 2.0, CW, 0.3, [{
            "runs": [{"text": d["kicker"], "size": 11, "color": accent, "bold": True,
                      "caps": True, "spacing": 200}]}])

        size = 50 if len(d["title"]) <= 40 else (42 if len(d["title"]) <= 62 else 34)
        self.text(s, self.mx(M, CW), 2.35, CW, 2.3, [{
            "runs": [{"text": d["title"], "size": size, "font": "serif", "bold": True,
                      "color": text}], "line": 1.03}])

        self.rect(s, M if not self.rtl else W - M - 1.5, 4.95, 1.5, 0.05, accent)
        self.text(s, self.mx(M, CW), 5.2, CW, 0.7, [{
            "runs": [{"text": d["subtitle"], "size": 18, "color": self.theme["muted"]}]}])
        self.footer(s, None)

    def slide_section(self, d):
        s = self.new_slide(inverted=True)
        accent = self.col("accent", True)
        number = display_numeral(d.get("number") or "01")
        self.text(s, self.mx(M - 0.06, 6.0), 0.35, 6.0, 2.9, [{
            "runs": [{"text": number, "size": 170, "font": "serif", "bold": True,
                      "color": accent, "alpha": 18}], "line": 0.9}])
        self.rect(s, M if not self.rtl else W - M - 1.3, 3.55, 1.3, 0.05, accent)
        self.text(s, self.mx(M, CW), 3.8, CW, 1.2, [{
            "runs": [{"text": d["title"], "size": 40, "font": "serif", "bold": True,
                      "color": self.col("text", True)}], "line": 1.02}])
        if d.get("subtitle"):
            self.text(s, self.mx(M, CW), 5.15, CW, 0.6, [{
                "runs": [{"text": d["subtitle"], "size": 17, "color": self.col("muted", True)}]}])
        self.footer(s, d.get("page"), inverted=True)

    def slide_bullets(self, d):
        s = self.new_slide()
        number = (d.get("kicker") or "").split("·")[0].strip()
        self.header(s, d.get("kicker"), d["title"],
                    width=(CW - 3.1) if number.isdigit() else None)
        # the part number as a large pale numeral in the corner the text leaves empty
        if number.isdigit():
            nx = W - M - 3.2 if not self.rtl else M
            self.text(s, nx, 0.35, 3.2, 1.7, [{
                "runs": [{"text": display_numeral(number), "size": 96, "font": "serif", "bold": True,
                          "color": self.theme["ghost"]}], "line": 0.9,
                "align": PP_ALIGN.RIGHT if not self.rtl else PP_ALIGN.LEFT}])
        bullets = d["bullets"]
        # the panel hugs its content instead of leaving a hollow half
        panel_h = min(4.0, max(2.6, 0.95 + len(bullets) * 0.85))
        self.rect(s, M, 2.88, CW, panel_h, self.theme["surface"], rounded=True)

        size = 24 if len(bullets) <= 3 else 20
        paras = []
        for i, b in enumerate(bullets):
            if d.get("numbered"):
                paras.append({
                    "runs": [{"text": "%02d   " % (i + 1), "size": size - 3, "font": "serif",
                              "bold": True, "color": self.theme["accent"]},
                             {"text": b, "size": size, "color": self.theme["text"]}],
                    "space_after": 20, "marl": 0.55, "line": 1.12})
            else:
                paras.append({
                    "runs": [{"text": b, "size": size, "color": self.theme["text"]}],
                    "space_after": 20, "bullet": self.theme["accent"], "marl": 0.4, "line": 1.12})
        self.text(s, self.mx(M + 0.55, CW - 1.1), 2.88, CW - 1.1, panel_h, paras,
                  anchor=MSO_ANCHOR.MIDDLE)
        self.footer(s, d.get("page"))

    def slide_two_column(self, d):
        s = self.new_slide()
        self.header(s, d.get("kicker"), d["title"])
        gap = 0.4
        cw = (CW - gap) / 2
        top = 2.95
        # height follows the number of wrapped lines, not the number of
        # bullets, so a long bullet never touches the bottom of its card
        cpl = 28 if self.lang == "ar" else 36
        lines = max(sum(max(1, -(-len(b) // cpl)) for b in c["bullets"])
                    for c in d["columns"])
        height = min(3.9, max(2.3, 1.3 + lines * 0.32))
        for i, column in enumerate(d["columns"]):
            x = self.mx(M + i * (cw + gap), cw)
            self.rect(s, x, top, cw, height, self.theme["surface"], rounded=True)
            self.text(s, x + 0.45, top + 0.36, cw - 0.9, 0.3, [{
                "runs": [{"text": column["header"], "size": 11, "color": self.theme["accent"],
                          "bold": True, "caps": True, "spacing": 140}]}])
            paras = [{"runs": [{"text": b, "size": 15.5, "color": self.theme["text"]}],
                      "space_after": 11, "bullet": self.theme["accent"], "marl": 0.28,
                      "line": 1.1} for b in column["bullets"]]
            self.text(s, x + 0.45, top + 0.95, cw - 0.9, height - 1.2, paras)
        self.footer(s, d.get("page"))

    def slide_quote(self, d):
        s = self.new_slide()
        fill = s.background.fill
        fill.solid()
        fill.fore_color.rgb = _rgb(self.theme["surface"])
        accent = self.theme["accent"]
        self.rect(s, M if not self.rtl else W - M - 0.07, 1.95, 0.07, 2.7, accent)
        size = 34 if len(d["text"]) < 120 else 28
        self.text(s, self.mx(M + 0.6, CW - 0.6), 1.55, CW - 0.6, 3.6, [{
            "runs": [{"text": d["text"], "size": size, "font": "serif",
                      "color": self.theme["text"]}], "line": 1.12}],
            anchor=MSO_ANCHOR.MIDDLE)
        self.text(s, self.mx(M + 0.6, CW - 0.6), 5.35, CW - 0.6, 0.3, [{
            "runs": [{"text": d["label"], "size": 10.5, "color": accent, "bold": True,
                      "caps": True, "spacing": 180}]}])
        self.footer(s, d.get("page"))

    def slide_stat(self, d):
        s = self.new_slide()
        self.text(s, self.mx(M, CW), 1.3, CW, 3.1, [{
            "runs": [{"text": d["value"], "size": 150, "font": "serif", "bold": True,
                      "color": self.theme["accent"]}], "line": 0.95}])
        self.rect(s, M, 4.55, CW, 0.008, self.theme["hairline"])
        self.text(s, self.mx(M, CW * 0.85), 4.85, CW * 0.85, 0.7, [{
            "runs": [{"text": d["label"], "size": 24, "color": self.theme["text"]}]}])
        if d.get("note"):
            self.text(s, self.mx(M, CW * 0.85), 5.6, CW * 0.85, 0.8, [{
                "runs": [{"text": d["note"], "size": 16, "color": self.theme["muted"]}]}])
        self.footer(s, d.get("page"))

    def slide_agenda(self, d):
        s = self.new_slide()
        self.header(s, "", d["title"])
        items = d["items"]
        cols = 2 if len(items) > 5 else 1
        per = (len(items) + cols - 1) // cols
        gap = 0.6
        colw = (CW - gap) / 2 if cols == 2 else CW
        top = 2.98
        rowh = min(0.8, (6.45 - top) / max(per, 1))
        for i, item in enumerate(items):
            c, r = i // per, i % per
            x = self.mx(M + c * (colw + gap), colw)
            y = top + r * rowh
            self.text(s, x, y, colw, rowh, [{
                "runs": [{"text": "%02d  " % (i + 1), "size": 12, "font": "serif",
                          "bold": True, "color": self.theme["accent"]},
                         {"text": item, "size": 17, "color": self.theme["text"]}]}])
            if r < per - 1:
                self.rect(s, x, y + rowh - 0.07, colw, 0.005, self.theme["hairline"])
        self.footer(s, d.get("page"))

    def slide_closing(self, d):
        s = self.new_slide(inverted=True)
        text_col = self.col("text", True)
        accent = self.col("accent", True)
        self.rect(s, M if not self.rtl else W - M - 1.4, 1.85, 1.4, 0.05, accent)
        self.text(s, self.mx(M, CW), 2.1, CW, 1.7, [{
            "runs": [{"text": d["title"], "size": 58, "font": "serif", "bold": True,
                      "color": text_col}], "line": 1.0}])
        self.text(s, self.mx(M, CW), 3.85, CW, 0.7, [{
            "runs": [{"text": d["subtitle"], "size": 18, "color": self.col("muted", True)}]}])

        band_y = H - 1.35
        self.rect(s, 0, band_y, W, 1.35, accent)
        band_text = self.theme["bg"]
        # owner and copyright are Latin: LTR paragraphs, aligned to the
        # reading edge of the deck
        band_align = PP_ALIGN.RIGHT if self.rtl else PP_ALIGN.LEFT
        self.text(s, self.mx(M, CW * 0.6), band_y + 0.3, CW * 0.6, 0.35, [{
            "runs": [{"text": OWNER, "size": 19, "font": "serif", "bold": True,
                      "color": band_text}], "rtl": False, "align": band_align}])
        self.text(s, self.mx(M, CW * 0.6), band_y + 0.74, CW * 0.6, 0.3, [{
            "runs": [{"text": COPYRIGHT, "size": 10, "color": band_text, "alpha": 82}],
            "rtl": False, "align": band_align}])
        tagline = TAGLINE.get(self.lang, TAGLINE["en"])
        tx = W - M - 4.2 if not self.rtl else M
        self.text(s, tx, band_y + 0.55, 4.2, 0.3, [{
            "runs": [{"text": tagline, "size": 11, "color": band_text, "alpha": 82}],
            "align": PP_ALIGN.RIGHT if not self.rtl else PP_ALIGN.LEFT}])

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
