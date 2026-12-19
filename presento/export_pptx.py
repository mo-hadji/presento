"""PPTX exporter: deck model -> a real .pptx that opens in PowerPoint/Slides.

Layout notes
------------
* 16:9, 13.333 x 7.5 inches, blank layout, every element placed by hand so
  RTL and LTR decks mirror each other exactly.
* Arabic: paragraph <a:pPr rtl="1"> plus right alignment, and the complex
  script font (<a:cs>) set to an Arabic-capable family. PowerPoint and
  LibreOffice both shape the Arabic themselves, so the text stays as real
  Unicode in the file (copyable, editable, searchable).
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

W, H = 13.333, 7.5
M = 0.9                      # side margin
FONT_LATIN = "Arial"         # present everywhere, has Latin glyphs
FONT_ARABIC = "Noto Sans Arabic"   # has the Arabic glyphs; falls back to Arial-ish
FONT_LATIN_HEAD = "Calibri"


def _rgb(hexstr: str) -> RGBColor:
    return RGBColor.from_string(hexstr)


class SlideWriter:
    def __init__(self, prs, theme, lang, rtl):
        self.prs = prs
        self.theme = theme
        self.lang = lang
        self.rtl = rtl
        self.cs_font = FONT_ARABIC if rtl else FONT_LATIN_HEAD
        self.latin_font = FONT_LATIN if rtl else FONT_LATIN_HEAD
        self.locale = {"ar": "ar-SA", "fr": "fr-FR", "en": "en-US"}[lang]

    # -- primitives ---------------------------------------------------------
    def slide(self):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        fill = s.background.fill
        fill.solid()
        fill.fore_color.rgb = _rgb(self.theme["bg"])
        return s

    def rect(self, s, x, y, w, h, color):
        shp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.fill.solid()
        shp.fill.fore_color.rgb = _rgb(color)
        shp.line.fill.background()
        shp.shadow.inherit = False
        return shp

    def textbox(self, s, x, y, w, h, anchor=MSO_ANCHOR.TOP):
        box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        return box

    def para(self, tf, first, text, size, color, bold=False, align=None,
             space_after=0, bullet=None, marl=0.0, spacing=None, rtl=None,
             font=None):
        rtl = self.rtl if rtl is None else rtl
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        if align is None:
            align = PP_ALIGN.RIGHT if rtl else PP_ALIGN.LEFT
        p.alignment = align
        pPr = p._p.get_or_add_pPr()
        if rtl:
            pPr.set("rtl", "1")
        if marl:
            pPr.set("marL", str(int(Inches(marl))))
            pPr.set("indent", str(int(-Inches(marl))))
        if space_after:
            p.space_after = Pt(space_after)
        if bullet:
            buClr = etree.SubElement(pPr, qn("a:buClr"))
            clr = etree.SubElement(buClr, qn("a:srgbClr"))
            clr.set("val", bullet)
            bf = etree.SubElement(pPr, qn("a:buFont"))
            bf.set("typeface", FONT_LATIN)
            bc = etree.SubElement(pPr, qn("a:buChar"))
            bc.set("char", "•")
        run = p.add_run()
        run.text = text
        f = run.font
        f.size = Pt(size)
        f.bold = bold
        f.name = font or self.latin_font
        f.color.rgb = _rgb(color)
        rPr = run._r.get_or_add_rPr()
        rPr.set("lang", self.locale)
        # Never letter-space Arabic: `spc` breaks the joining between letters.
        if spacing and not rtl:
            rPr.set("spc", str(spacing))
        cs = rPr.find(qn("a:cs"))
        if cs is None:
            cs = etree.SubElement(rPr, qn("a:cs"))
        cs.set("typeface", self.cs_font)
        return p

    # -- shared furniture ---------------------------------------------------
    def header(self, s, title):
        size = 28 if len(title) <= 44 else (24 if len(title) <= 64 else 21)
        sq_x = W - M - 0.13 if self.rtl else M
        self.rect(s, sq_x, 0.63, 0.13, 0.13, self.theme["accent"])
        box_w = W - 2 * M - 0.4
        box_x = W - M - 0.4 - box_w if self.rtl else M + 0.4
        box = self.textbox(s, box_x, 0.45, box_w, 1.25)
        self.para(box.text_frame, True, title, size, self.theme["text"], bold=True)
        self.rect(s, M, 1.8, W - 2 * M, 0.012, self.theme["rule"])

    def footer(self, s, page):
        """Page number on the reading side; digits stay LTR inside the run."""
        if not page:
            return
        if self.rtl:
            box = self.textbox(s, W - M - 1.6, 6.98, 1.6, 0.3)
            align = PP_ALIGN.RIGHT
        else:
            box = self.textbox(s, M, 6.98, 1.6, 0.3)
            align = PP_ALIGN.LEFT
        self.para(box.text_frame, True, page, 10, self.theme["muted"],
                  align=align, rtl=False)

    # -- slide types --------------------------------------------------------
    def title_slide(self, s, data):
        bar_x = W - 0.28 if self.rtl else 0.0
        self.rect(s, bar_x, 0, 0.28, H, self.theme["accent"])

        box_w = W - 2 * M - 0.1
        box_x = W - M - box_w if self.rtl else M
        kick = self.textbox(s, box_x, 2.0, box_w, 0.4)
        self.para(kick.text_frame, True, data["kicker"], 12, self.theme["accent"],
                  spacing=300 if not self.rtl else None)

        title = data["title"]
        size = 42 if len(title) <= 34 else (34 if len(title) <= 52 else (28 if len(title) <= 74 else 24))
        tbox = self.textbox(s, box_x, 2.5, box_w, 1.8)
        self.para(tbox.text_frame, True, title, size, self.theme["text"], bold=True)

        rule_x = W - M - 1.6 if self.rtl else M
        self.rect(s, rule_x, 4.45, 1.6, 0.07, self.theme["accent"])

        sub = self.textbox(s, box_x, 4.78, box_w, 0.8)
        self.para(sub.text_frame, True, data["subtitle"], 20, self.theme["muted"])

        foot = self.textbox(s, box_x, 6.9, box_w, 0.35)
        self.para(foot.text_frame, True, data.get("footer", "Presento"), 10,
                  self.theme["muted"])

    def agenda_slide(self, s, data):
        self.header(s, data["title"])
        items = data["items"]
        two_cols = len(items) > 4
        col_w = 5.45 if two_cols else W - 2 * M
        gap = W - 2 * M - 2 * col_w
        rows = (len(items) + 1) // 2 if two_cols else len(items)
        longest = max(len(i) for i in items)
        size = 19 if (not two_cols or longest <= 32) else 17
        top = 2.3
        step = min(0.95, 4.7 / max(rows, 1))
        for i, item in enumerate(items):
            col = 0 if not two_cols else i % 2
            row = i if not two_cols else i // 2
            if self.rtl:
                x = W - M - col_w - col * (col_w + gap)
            else:
                x = M + col * (col_w + gap)
            box = self.textbox(s, x, top + row * step, col_w, step)
            tf = box.text_frame
            p = self.para(tf, True, "%02d  " % (i + 1) + item, size,
                          self.theme["text"], space_after=0, marl=0.45)
            # paint the number in the accent colour
            p.runs[0].text = "%02d  " % (i + 1)
            p.runs[0].font.color.rgb = _rgb(self.theme["accent"])
            p.runs[0].font.bold = True
            run2 = p.add_run()
            run2.text = item
            run2.font.size = Pt(size)
            run2.font.name = self.latin_font
            run2.font.color.rgb = _rgb(self.theme["text"])
            rPr = run2._r.get_or_add_rPr()
            rPr.set("lang", self.locale)
            cs = rPr.find(qn("a:cs"))
            if cs is None:
                cs = etree.SubElement(rPr, qn("a:cs"))
            cs.set("typeface", self.cs_font)
        self.footer(s, data.get("page"))

    def content_slide(self, s, data):
        self.header(s, data["title"])
        bullets = data["bullets"]
        size = 24 if len(bullets) <= 3 else 20
        space = 26 if len(bullets) <= 3 else 16
        # Centre the block in the space between the rule and the footer.
        block_h = len(bullets) * (size * 1.55 + space) / 72.0
        top = max(2.25, 4.4 - block_h / 2)
        box = self.textbox(s, M, top, W - 2 * M, min(block_h + 0.4, 6.8 - top))
        tf = box.text_frame
        for i, b in enumerate(bullets):
            self.para(tf, i == 0, b, size, self.theme["text"],
                      space_after=space, bullet=self.theme["accent"], marl=0.36)

        # Oversized faint section number in the corner opposite the text flow.
        num = data.get("number")
        if num:
            wx = M - 0.05 if self.rtl else W - M - 2.55
            wbox = self.textbox(s, wx, 4.75, 2.6, 2.15, anchor=MSO_ANCHOR.BOTTOM)
            self.para(wbox.text_frame, True, num, 110, self.theme["watermark"],
                      bold=True, align=PP_ALIGN.LEFT if self.rtl else PP_ALIGN.RIGHT)
        self.footer(s, data.get("page"))

    def closing_slide(self, s, data):
        box_w = W - 2 * M
        self.rect(s, W / 2 - 0.8, 2.55, 1.6, 0.07, self.theme["accent"])
        tbox = self.textbox(s, M, 2.9, box_w, 1.6)
        self.para(tbox.text_frame, True, data["title"], 54, self.theme["text"],
                  bold=True, align=PP_ALIGN.CENTER)
        sbox = self.textbox(s, M, 4.55, box_w, 0.9)
        self.para(sbox.text_frame, True, data["subtitle"], 20, self.theme["muted"],
                  align=PP_ALIGN.CENTER)
        foot = self.textbox(s, M, 6.9, box_w, 0.35)
        self.para(foot.text_frame, True, data.get("footer", "Presento"), 10,
                  self.theme["muted"], align=PP_ALIGN.CENTER)


def build_pptx(deck: dict, out_path: str) -> str:
    theme = T.get(deck.get("theme"))
    rtl = deck.get("dir") == "rtl"
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    w = SlideWriter(prs, theme, deck.get("lang", "en"), rtl)

    handlers = {
        "title": w.title_slide,
        "agenda": w.agenda_slide,
        "content": w.content_slide,
        "closing": w.closing_slide,
    }
    for data in deck["slides"]:
        s = w.slide()
        handlers[data["type"]](s, data)

    # document properties, so the file is identifiable later
    cp = prs.core_properties
    cp.title = deck.get("title", "Presentation")
    cp.author = "Presento"
    cp.subject = deck.get("topic", "")
    prs.save(out_path)
    return out_path
