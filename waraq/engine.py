"""Turns a topic into a deck model.

Two planners live behind one function: Gemini (waraq/ai.py) when a key is
present and the response validates, and the template planner below otherwise.
Both produce the same DECK SHAPE, which is what the exporters and the browser
preview read.

DECK SHAPE
----------
{
  "topic": str, "title": str,
  "lang": "ar"|"fr"|"en", "dir": "rtl"|"ltr", "lang_name": str,
  "theme": "paper"|"ink"|"chalk"|"clay",
  "engine": "ai"|"template",
  "slides": [
    {"type": "title",      "kicker", "title", "subtitle"},
    {"type": "agenda",     "title", "items": [str]},
    {"type": "section",    "number": "01", "title", "subtitle"},
    {"type": "bullets",    "kicker", "title", "bullets": [str], "numbered": bool},
    {"type": "two-column", "title", "columns": [{"header", "bullets"}, ...]},
    {"type": "quote",      "text", "label"},
    {"type": "stat",       "value", "label", "note"},
    {"type": "closing",    "title", "subtitle"},
  ]
}
"""

from __future__ import annotations

import re
import unicodedata

from . import ai
from . import art
from . import content as C
from . import themes as T

LENGTHS = {"short": 7, "standard": 10, "long": 12}

SLIDE_TYPES = {"title", "agenda", "section", "bullets", "content", "two-column",
               "quote", "stat", "closing"}

_LEAD_NOISE = [
    r"^(a\s+)?presentation\s+(about|on|of)\s+",
    r"^slide\s*deck\s+(about|on)\s+",
    r"^(une\s+)?présentation\s+(sur|de|du)\s+",
    r"^exposé\s+(sur|de)\s+",
    r"^(عرض\s+تقديمي\s+)?(حول|عن|بخصوص)\s+",
    r"^تقديم\s+(حول|عن)\s+",
    r"^(مقدمة\s+عن|مقدمة\s+حول)\s+",
]

_FR_HINTS = {
    "le", "la", "les", "des", "du", "une", "un", "et", "pour", "avec", "dans",
    "sur", "comment", "pourquoi", "quel", "quelle", "est", "sont", "au", "aux",
    "transformation", "numérique", "gestion", "entreprise", "santé", "énergie",
}

_SMALL_WORDS = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in",
                "into", "of", "on", "or", "the", "to", "vs", "with", "via"}

_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")


def _fold(text: str) -> str:
    nfd = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def clean_topic(raw: str) -> str:
    topic = _norm(raw).strip(" .!?،؛:;-")
    changed = True
    while changed:
        changed = False
        for pattern in _LEAD_NOISE:
            new = re.sub(pattern, "", topic, flags=re.IGNORECASE).strip()
            if new and new != topic:
                topic, changed = new, True
    return topic or _norm(raw)


def detect_lang(text: str) -> str:
    if _ARABIC_RE.search(text):
        return "ar"
    words = re.findall(r"[a-zA-ZÀ-ÿ']+", text.lower())
    if not words:
        return "en"
    if sum(1 for w in words if w in _FR_HINTS) >= max(1, len(words) // 3):
        return "fr"
    if any(ch in text for ch in "àâçéèêëîïôûùüÿœæ"):
        return "fr"
    return "en"


def _keyword_hit(kw_folded: str, folded: str) -> bool:
    """Arabic attaches prefixes (ال، و، ب) and suffixes, so match inside words."""
    if _ARABIC_RE.search(kw_folded):
        return kw_folded in folded
    return re.search(r"(?<!\w)" + re.escape(kw_folded) + r"(?!\w)", folded) is not None


def detect_category(topic: str) -> str:
    folded = _fold(topic)
    best, best_score = "general", 0
    for name, pack in C.CATEGORIES.items():
        score = 0
        for kw in pack["keywords"]:
            kw_folded = _fold(kw)
            if _keyword_hit(kw_folded, folded):
                score += 2 if len(kw_folded) > 4 else 1
        if score > best_score:
            best, best_score = name, score
    return best


def smart_title(text: str, lang: str) -> str:
    text = _norm(text)
    if lang == "ar":
        return text
    if lang == "fr":
        return text[:1].upper() + text[1:]
    out = []
    for i, w in enumerate(text.split(" ")):
        if w.isupper() and len(w) > 1:
            out.append(w)
        elif i > 0 and w.lower() in _SMALL_WORDS:
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def requested_length(topic: str) -> str | None:
    m = re.search(r"(\d{1,2})\s*(slides?|diapositives?|شرائح|شريحة)", topic, re.IGNORECASE)
    if not m:
        return None
    n = int(m.group(1))
    if n <= 8:
        return "short"
    if n <= 11:
        return "standard"
    return "long"


# ─────────────────────────────────────────────────────────────────────────────
# Validation - the contract the model output has to meet
# ─────────────────────────────────────────────────────────────────────────────
def _clean_str(value, limit=220, allow_empty=False) -> str:
    if not isinstance(value, str):
        raise ValueError("expected text, got %r" % (type(value).__name__,))
    text = _norm(value)
    if not text:
        if allow_empty:
            return ""
        raise ValueError("empty text")
    return text[:limit]


def _clean_list(value, limit=6, item_limit=160) -> list:
    if not isinstance(value, list) or not value:
        raise ValueError("expected a non-empty list")
    out = [_clean_str(v, item_limit) for v in value[:limit]]
    return [v for v in out if v]


def validate_deck(deck: dict) -> dict:
    """Normalise a deck from the model or the templates. Raises ValueError."""
    if not isinstance(deck, dict):
        raise ValueError("deck must be an object")
    slides = deck.get("slides")
    if not isinstance(slides, list) or len(slides) < 3:
        raise ValueError("deck needs at least three slides")

    lang = deck.get("lang")
    if lang not in C.LANGS:
        raise ValueError("unknown language: %r" % (lang,))

    clean = []
    for raw in slides:
        if not isinstance(raw, dict):
            raise ValueError("slide must be an object")
        kind = raw.get("type")
        if kind == "content":            # older name for the same layout
            kind = "bullets"
        if kind not in SLIDE_TYPES:
            raise ValueError("unknown slide type: %r" % (raw.get("type"),))

        if kind == "title":
            clean.append({"type": "title",
                          "kicker": _clean_str(raw.get("kicker") or C.LABELS[lang]["kicker"], 40),
                          "title": _clean_str(raw.get("title"), 120),
                          "subtitle": _clean_str(raw.get("subtitle") or C.LABELS[lang]["subtitle"], 160)})
        elif kind == "agenda":
            clean.append({"type": "agenda",
                          "title": _clean_str(raw.get("title") or C.LABELS[lang]["agenda"], 60),
                          "items": _clean_list(raw.get("items"), limit=9, item_limit=110)})
        elif kind == "section":
            number = _clean_str(raw.get("number") or "01", 4)
            clean.append({"type": "section",
                          "number": number,
                          "title": _clean_str(raw.get("title"), 80),
                          "subtitle": _clean_str(raw.get("subtitle") or "", 160, allow_empty=True)})
        elif kind == "bullets":
            clean.append({"type": "bullets",
                          "kicker": _clean_str(raw.get("kicker") or "", 40, allow_empty=True),
                          "title": _clean_str(raw.get("title"), 110),
                          "bullets": _clean_list(raw.get("bullets"), limit=5),
                          "numbered": bool(raw.get("numbered"))})
        elif kind == "two-column":
            cols = raw.get("columns")
            if not isinstance(cols, list) or len(cols) != 2:
                raise ValueError("two-column needs exactly two columns")
            clean.append({"type": "two-column",
                          "kicker": _clean_str(raw.get("kicker") or "", 40, allow_empty=True),
                          "title": _clean_str(raw.get("title"), 110),
                          "columns": [{"header": _clean_str(c.get("header"), 60),
                                       "bullets": _clean_list(c.get("bullets"), limit=4, item_limit=120)}
                                      for c in cols]})
        elif kind == "quote":
            clean.append({"type": "quote",
                          "text": _clean_str(raw.get("text"), 200),
                          "label": _clean_str(raw.get("label") or C.LABELS[lang]["key_idea"], 40)})
        elif kind == "stat":
            clean.append({"type": "stat",
                          "value": _clean_str(raw.get("value"), 12),
                          "label": _clean_str(raw.get("label"), 90),
                          "note": _clean_str(raw.get("note") or "", 140, allow_empty=True)})
        elif kind == "closing":
            clean.append({"type": "closing",
                          "title": _clean_str(raw.get("title") or C.LABELS[lang]["thanks"], 60),
                          "subtitle": _clean_str(raw.get("subtitle") or C.LABELS[lang]["thanks_sub"], 160)})

    # shape: a title first, a closing last
    if clean[0]["type"] != "title":
        clean.insert(0, {"type": "title",
                         "kicker": C.LABELS[lang]["kicker"],
                         "title": deck.get("title") or "Untitled",
                         "subtitle": C.LABELS[lang]["subtitle"]})
    if clean[-1]["type"] != "closing":
        clean.append({"type": "closing",
                      "title": C.LABELS[lang]["thanks"],
                      "subtitle": C.LABELS[lang]["thanks_sub"]})

    deck["slides"] = clean
    deck["theme"] = deck.get("theme") if deck.get("theme") in T.THEMES else T.DEFAULT_THEME
    deck["dir"] = C.LANGS[lang]["dir"]
    deck["lang_name"] = C.LANGS[lang]["name"]
    deck.setdefault("engine", "template")
    deck.setdefault("title", clean[0]["title"])
    for i, s in enumerate(clean, start=1):
        s["page"] = "%d / %d" % (i, len(clean))
    art.assign(deck)
    return deck


# ─────────────────────────────────────────────────────────────────────────────
# Template planner
# ─────────────────────────────────────────────────────────────────────────────
def _section(template, lang, topic):
    title_tpl = template["title"]
    title = title_tpl.format(topic=topic)
    if "{topic}" in title_tpl and len(title) > 110:
        title = title_tpl.split("{topic}", 1)[1].lstrip(": :").strip()
        title = title[:1].upper() + title[1:] if lang != "ar" else title
    return {"title": _norm(title), "bullets": [b.format(topic=topic) for b in template["bullets"]]}


def _pick_quote(lang, topic):
    options = C.QUOTES[lang]
    return options[sum(ord(c) for c in topic) % len(options)].format(topic=topic)


def template_deck(topic, lang, theme, length):
    labels = C.LABELS[lang]
    parts = C.PARTS[lang]
    pack = C.CATEGORIES[detect_category(topic)][lang]
    sections = [_section(t, lang, topic) for t in pack]
    s1, s2, s3, s4, s5 = sections
    next_steps = _section(C.UNIVERSAL["next_steps"][lang], lang, topic)
    takeaways = _section(C.UNIVERSAL["takeaways"][lang], lang, topic)
    deck_title = smart_title(topic, lang)

    k = lambda n: "%02d · %s" % (n, parts[n - 1])
    two_sides_title = labels.get("two_sides") or s4["title"]

    if length == "short":
        content = [s1, s2]
        order = ["title", "agenda", "bullets", "bullets", "quote", "takeaways", "closing"]
    elif length == "long":
        content = [s1, s2, s3]
        order = ["title", "agenda", "section", "bullets", "bullets", "bullets", "quote",
                 "section", "two-column", "next", "takeaways", "closing"]
    else:
        content = [s1, s2]
        order = ["title", "agenda", "section", "bullets", "bullets", "quote",
                 "two-column", "next", "takeaways", "closing"]

    agenda_titles = [c["title"] for c in content]
    if "two-column" in order:
        agenda_titles.append(two_sides_title)
    if "next" in order:
        agenda_titles.append(next_steps["title"])
    agenda_titles.append(takeaways["title"])

    slides = []
    content_i = 0
    for kind in order:
        if kind == "title":
            slides.append({"type": "title", "kicker": labels["kicker"],
                           "title": deck_title, "subtitle": labels["subtitle"]})
        elif kind == "agenda":
            slides.append({"type": "agenda", "title": labels["agenda"], "items": agenda_titles})
        elif kind == "section":
            n = 1 if not any(s["type"] == "section" for s in slides) else 2
            slides.append({"type": "section", "number": "%02d" % n,
                           "title": parts[n - 1], "subtitle": topic})
        elif kind == "bullets":
            sec = content[content_i]
            content_i += 1
            slides.append({"type": "bullets", "kicker": k(1 if content_i <= 2 else 2),
                           "title": sec["title"], "bullets": sec["bullets"]})
        elif kind == "quote":
            slides.append({"type": "quote", "text": _pick_quote(lang, topic),
                           "label": labels["key_idea"]})
        elif kind == "two-column":
            slides.append({"type": "two-column", "kicker": k(2), "title": two_sides_title,
                           "columns": [{"header": s4["title"], "bullets": s4["bullets"]},
                                       {"header": s5["title"], "bullets": s5["bullets"]}]})
        elif kind == "next":
            slides.append({"type": "bullets", "kicker": k(2), "title": next_steps["title"],
                           "bullets": next_steps["bullets"]})
        elif kind == "takeaways":
            slides.append({"type": "bullets", "kicker": k(2), "title": takeaways["title"],
                           "bullets": takeaways["bullets"], "numbered": True})
        elif kind == "closing":
            slides.append({"type": "closing", "title": labels["thanks"],
                           "subtitle": labels["thanks_sub"]})

    return {"topic": topic, "title": deck_title, "lang": lang, "theme": theme,
            "engine": "template", "slides": slides}


_SLIDE_WORD = r"(?:slides?|diapos?(?:itives?)?|شرائح|شريحة)"
_MIN_SLIDES, _MAX_SLIDES = 7, 12


def brief_slides(brief: str) -> int | None:
    """A slide count stated in the brief, clamped to what the app can build."""
    if not brief:
        return None
    m = (re.search(r"(\d{1,2})\s*" + _SLIDE_WORD, brief, re.I)
         or re.search(_SLIDE_WORD + r"\s*[:\-]?\s*(\d{1,2})", brief, re.I))
    if not m:
        return None
    try:
        n = int(m.group(1))
    except (TypeError, ValueError):
        return None
    return max(_MIN_SLIDES, min(_MAX_SLIDES, n)) if 5 <= n <= 20 else None


def build_deck(topic_raw: str, lang: str = "auto", theme: str = T.DEFAULT_THEME,
               length: str = "standard", use_model: bool = True,
               brief: str = "") -> dict:
    raw = _norm(topic_raw)
    if not raw:
        raise ValueError("empty topic")

    lang = (lang or "auto").lower()
    if lang not in C.LANGS:
        lang = detect_lang(raw)
    length = (length or "").lower()
    if length not in LENGTHS:
        length = requested_length(raw) or "standard"
    if theme not in T.THEMES:
        theme = T.DEFAULT_THEME

    topic = clean_topic(raw)

    brief = ai.clean_brief(brief)
    if use_model:
        deck = ai.generate_deck(topic, lang, length,
                                brief_slides(brief) or LENGTHS[length], brief)
        if deck:
            deck["topic"] = topic
            deck["lang"] = lang
            deck["theme"] = theme
            deck["engine"] = "ai"
            return validate_deck(deck)

    return validate_deck(template_deck(topic, lang, theme, length))


def slug(text: str, lang: str = "en") -> str:
    folded = _fold(text)
    ascii_only = re.sub(r"[^a-z0-9]+", "-", folded).strip("-")
    if len(ascii_only) < 3:
        ascii_only = "waraq-deck"
    return ascii_only[:60]
