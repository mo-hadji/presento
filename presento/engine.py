"""Turns a topic into a deck model.

The deck model is a plain dict that the PPTX exporter, the PDF exporter and
the browser preview all read. Nothing downstream knows how it was produced,
which is what makes the Gemini swap (see generate_deck_with_model) safe.

DECK SHAPE
----------
{
  "topic":  str,              # what the user typed, cleaned
  "title":  str,              # title-slide headline
  "lang":   "ar" | "fr" | "en",
  "dir":    "rtl" | "ltr",
  "lang_name": str,
  "theme":  "midnight" | "sand" | "ocean" | "graphite",
  "length": "short" | "standard" | "long",
  "slides": [
    {"type": "title",     "kicker", "title", "subtitle", "footer"},
    {"type": "agenda",    "title", "items": [str]},
    {"type": "content",   "title", "bullets": [str], "number": "03"},
    {"type": "closing",   "title", "subtitle", "footer"},
  ]
}
"""

from __future__ import annotations

import re
import unicodedata

from . import content as C
from . import themes as T

LENGTHS = {"short": 3, "standard": 5, "long": 5}

# Phrases people put in front of a topic that add nothing to a slide title.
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
    """Lowercase and strip accents so keyword matching is forgiving."""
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
    """Arabic attaches prefixes (ال، و، ب) and suffixes, so match inside words.

    Latin keywords get word boundaries so 'ai' does not fire inside 'said'.
    """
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
    words = text.split(" ")
    out = []
    for i, w in enumerate(words):
        if w.isupper() and len(w) > 1:      # keep acronyms: AI, SME, PPTX
            out.append(w)
        elif i > 0 and w.lower() in _SMALL_WORDS:
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def requested_length(topic: str) -> str | None:
    """Let a topic ask for its own size: '10 slides', '8 diapositives'."""
    m = re.search(r"(\d{1,2})\s*(slides?|diapositives?|شرائح|شريحة)", topic, re.IGNORECASE)
    if not m:
        return None
    n = int(m.group(1))
    if n <= 8:
        return "short"
    if n <= 11:
        return "standard"
    return "long"


def _section(pack_sections, template, lang, topic):
    """Render one section template, dropping a long '{topic}:' prefix if needed."""
    title_tpl = template["title"]
    title = title_tpl.format(topic=topic)
    if "{topic}" in title_tpl and len(title) > 110:
        title = title_tpl.split("{topic}", 1)[1].lstrip(": :").strip()
        title = title[:1].upper() + title[1:] if lang != "ar" else title
    bullets = [b.format(topic=topic) for b in template["bullets"]]
    return {"title": _norm(title), "bullets": bullets}


# ─────────────────────────────────────────────────────────────────────────────
# MODEL SWAP POINT
# ─────────────────────────────────────────────────────────────────────────────
def generate_deck_with_model(topic: str, lang: str, theme: str, length: str) -> dict | None:
    """Replace this with a Gemini call when we have an API key.

    Contract: return a dict in the DECK SHAPE documented at the top of this
    module, or None to fall back to the template planner below. Ask the model
    for JSON with exactly the slide types 'title' | 'agenda' | 'content' |
    'closing', keep bullets to 3 per content slide and under ~70 characters,
    and write the slide text in `lang` (Arabic must be real RTL text, not
    transliteration). Validate whatever comes back before returning it:
    `validate_deck()` below is the check the template path already passes.

    Left unwired on purpose: no key yet, and a silent fallback is safer than a
    half-configured model call in a demo.
    """
    return None


def validate_deck(deck: dict) -> dict:
    """Minimal shape check so a bad model response can't reach the exporters."""
    if not isinstance(deck, dict):
        raise ValueError("deck must be a dict")
    slides = deck.get("slides")
    if not isinstance(slides, list) or len(slides) < 3:
        raise ValueError("deck needs at least three slides")
    for s in slides:
        if s.get("type") not in {"title", "agenda", "content", "closing"}:
            raise ValueError("unknown slide type: %r" % (s.get("type"),))
        if not isinstance(s.get("title"), str) or not s["title"].strip():
            raise ValueError("every slide needs a title")
        if s["type"] in {"content", "agenda"}:
            items = s.get("bullets") or s.get("items") or []
            if not items:
                raise ValueError("content slides need at least one line")
    if deck.get("lang") not in C.LANGS:
        raise ValueError("unknown language")
    deck.setdefault("theme", T.DEFAULT_THEME)
    deck.setdefault("dir", C.LANGS[deck["lang"]]["dir"])
    deck.setdefault("lang_name", C.LANGS[deck["lang"]]["name"])
    return deck


def build_deck(topic_raw: str, lang: str = "auto", theme: str = T.DEFAULT_THEME,
               length: str = "standard") -> dict:
    raw = _norm(topic_raw)
    if not raw:
        raise ValueError("empty topic")

    lang = (lang or "auto").lower()
    if lang not in C.LANGS:
        lang = detect_lang(raw)
    length = (length or "").lower()
    if length not in LENGTHS:
        length = requested_length(raw) or "standard"

    topic = clean_topic(raw)
    category = detect_category(topic)
    labels = C.LABELS[lang]
    pack = C.CATEGORIES[category][lang]
    deck_title = smart_title(topic, lang)

    modelled = generate_deck_with_model(topic, lang, theme, length)
    if modelled:
        modelled.setdefault("topic", topic)
        modelled.setdefault("title", deck_title)
        return validate_deck(modelled)

    # ---- template planner ---------------------------------------------------
    n_cat = LENGTHS[length]
    sections = [_section(pack, t, lang, topic) for t in pack[:n_cat]]
    if length in {"standard", "long"}:
        sections.append(_section(pack, C.UNIVERSAL["next_steps"][lang], lang, topic))
        sections.append(_section(pack, C.UNIVERSAL["takeaways"][lang], lang, topic))
    else:
        sections.append(_section(pack, C.UNIVERSAL["next_steps"][lang], lang, topic))
    if length == "long":
        sections.append(_section(pack, C.UNIVERSAL["discussion"][lang], lang, topic))
        sections.append(_section(pack, C.UNIVERSAL["learn_more"][lang], lang, topic))

    slides = [{
        "type": "title",
        "kicker": labels["kicker"],
        "title": deck_title,
        "subtitle": labels["subtitle"],
        "footer": "Presento",
    }, {
        "type": "agenda",
        "title": labels["agenda"],
        "items": [s["title"] for s in sections],
    }]

    for i, sec in enumerate(sections, start=1):
        slides.append({
            "type": "content",
            "title": sec["title"],
            "bullets": sec["bullets"],
            "number": "%02d" % i,
        })

    slides.append({
        "type": "closing",
        "title": labels["thanks"],
        "subtitle": labels["thanks_sub"],
        "footer": labels["closing_note"],
    })

    for i, s in enumerate(slides, start=1):
        s["page"] = "%d / %d" % (i, len(slides))

    deck = {
        "topic": topic,
        "title": deck_title,
        "lang": lang,
        "dir": C.LANGS[lang]["dir"],
        "lang_name": C.LANGS[lang]["name"],
        "theme": theme if theme in T.THEMES else T.DEFAULT_THEME,
        "length": length,
        "category": category,
        "slides": slides,
    }
    return validate_deck(deck)


def slug(text: str, lang: str = "en") -> str:
    """Filesystem-safe file stem. Arabic/French titles fall back to ascii."""
    folded = _fold(text)
    ascii_only = re.sub(r"[^a-z0-9]+", "-", folded).strip("-")
    if len(ascii_only) < 3:
        ascii_only = "presentation"
    return ascii_only[:60]
