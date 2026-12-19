"""Illustration and icon library.

Every slide gets a graphic: a flat vector illustration on the navy panel that
runs down the trailing edge, and an icon in the kicker pill.

The illustrations are unDraw (undraw.co, free for commercial use, see
assets/ATTRIBUTION.md), recoloured at build time to the Waraq palette so the
whole deck looks drawn by one hand. The icons are Lucide (ISC).

The picker is deterministic: the same slide text always gets the same
illustration, and a slide whose words match nothing gets the neutral fallback
rather than an empty panel.
"""

from __future__ import annotations

import hashlib
import os
import re

ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
PNG_DIR = os.path.join(ASSET_DIR, "png")

# slug -> the words that pull a slide toward it (en / fr / ar stems)
ILLUSTRATIONS = {
    "ideas": ["idea", "ideas", "concept", "brainstorm", "innovation", "ideation",
              "idée", "idees", "innovation", "créativ",
              "فكرة", "أفكار", "ابتكار", "إبداع"],
    "goal": ["goal", "goals", "objective", "aim", "vision", "mission", "priorit",
             "objectif", "but", "vision", "priorit",
             "هدف", "أهداف", "غاية", "رؤية", "أولوية"],
    "target": ["target", "strategy", "strategic", "plan", "roadmap", "approach",
               "stratégie", "plan", "feuille de route",
               "استراتيجية", "خطة", "مسار", "توجه"],
    "growth-analytics": ["growth", "grow", "increase", "performance", "kpi", "progress",
                         "croissance", "progrès", "performance",
                         "نمو", "تطور", "أداء", "مؤشر"],
    "charts": ["data", "chart", "statistic", "numbers", "figure", "metric", "measure",
               "donnée", "chiffre", "statistique", "mesure",
               "بيانات", "أرقام", "إحصاء", "مؤشرات"],
    "business-analytics": ["analysis", "report", "research", "study", "review", "diagnos",
                           "analyse", "rapport", "étude", "diagnostic",
                           "تحليل", "تقرير", "دراسة", "تشخيص"],
    "team-collaboration": ["team", "teamwork", "collaborat", "people", "staff", "together",
                           "équipe", "collaborat", "personnes", "ensemble",
                           "فريق", "تعاون", "فريق العمل", "معا"],
    "meeting": ["meeting", "workshop", "discussion", "session", "workshop", "interview",
                "réunion", "atelier", "entretien",
                "اجتماع", "ورشة", "لقاء", "نقاش"],
    "launching": ["launch", "start", "startup", "begin", "kick", "rollout", "deploy",
                  "lancement", "démarrage", "lancer",
                  "إطلاق", "انطلاق", "بداية", "تأسيس"],
    "finance": ["finance", "financial", "budget", "cost", "price", "revenue", "money",
                "finance", "budget", "coût", "prix", "revenu",
                "مالية", "ميزانية", "تكلفة", "سعر", "إيراد"],
    "invest": ["invest", "investor", "funding", "capital", "return", "profit", "roi",
               "investis", "capital", "rentab", "profit",
               "استثمار", "مستثمر", "تمويل", "ربح", "عائد"],
    "security": ["security", "secure", "risk", "protect", "safety", "threat", "compliance",
                 "sécurité", "risque", "protection", "conformité",
                 "أمن", "مخاطر", "حماية", "سلامة", "امتثال"],
    "education": ["education", "school", "teach", "learn", "training", "student", "course",
                  "éducation", "école", "formation", "apprent", "étudiant",
                  "تعليم", "مدرسة", "تكوين", "تلميذ", "طالب", "تعلم"],
    "presentation": ["presentation", "slide", "deck", "speech", "pitch",
                     "présentation", "discours",
                     "عرض", "تقديم", "خطاب"],
    "environment": ["environment", "climate", "energy", "sustain", "green", "carbon", "water",
                    "environnement", "climat", "énergie", "durable",
                    "بيئة", "مناخ", "طاقة", "استدامة", "ماء"],
    "city-life": ["city", "urban", "infrastructure", "transport", "mobility", "building", "road",
                  "ville", "urbain", "infrastructure", "transport", "mobilité",
                  "مدينة", "حضري", "بنية", "نقل", "طريق"],
    "marketing": ["marketing", "brand", "communication", "customer", "client", "market", "audience",
                  "marketing", "marque", "communication", "client", "marché",
                  "تسويق", "علامة", "تواصل", "زبون", "سوق", "عميل"],
    "mobile-app": ["digital", "app", "mobile", "platform", "software", "technology", "tech",
                   "numérique", "application", "plateforme", "technologie",
                   "رقمي", "تطبيق", "منصة", "تكنولوجيا", "تقني"],
}

ICONS = ["lightbulb", "target", "trending-up", "users", "rocket", "shield-check",
         "wallet", "graduation-cap", "globe", "sparkles", "leaf", "cpu"]

# the words that pick the pill icon, checked in order
ICON_RULES = [
    ("shield-check", ["risk", "secur", "protect", "أمن", "مخاطر", "sécur", "risque"]),
    ("wallet", ["cost", "budget", "financ", "invest", "price", "تكلفة", "مالية", "استثمار",
                "coût", "budget", "financ"]),
    ("trending-up", ["growth", "performance", "kpi", "نمو", "أداء", "croissance", "perform"]),
    ("users", ["team", "people", "فريق", "تعاون", "équipe", "collaborat"]),
    ("graduation-cap", ["learn", "educat", "train", "تعليم", "تكوين", "formation", "apprent"]),
    ("leaf", ["environment", "climate", "energy", "بيئة", "مناخ", "طاقة", "climat", "énergi"]),
    ("globe", ["market", "global", "world", "city", "سوق", "عالم", "مدينة", "marché", "monde"]),
    ("cpu", ["digital", "ai", "tech", "data", "رقمي", "تكنولوجيا", "بيانات", "numérique", "donné"]),
    ("rocket", ["launch", "start", "growth", "إطلاق", "انطلاق", "lancement", "démarrage"]),
    ("target", ["strategy", "goal", "target", "plan", "استراتيجية", "هدف", "خطة", "stratégie"]),
]

# the order section pages take pictures in when their own words do not settle
# it: a section is a full-bleed page, so it needs a drawing of its own and no
# two sections in a row may repeat one
SECTION_POOL = ["target", "growth-analytics", "business-analytics", "team-collaboration",
                "launching", "charts", "meeting", "presentation", "city-life", "invest",
                "environment", "education", "marketing", "mobile-app", "security",
                "finance", "goal", "ideas"]

FALLBACK = "ideas"
FALLBACK_ICON = "lightbulb"


def _blob(slide: dict) -> str:
    parts = []
    for key in ("title", "kicker", "subtitle", "text", "label", "note", "header", "value"):
        v = slide.get(key)
        if isinstance(v, str):
            parts.append(v)
    for key in ("bullets", "items"):
        v = slide.get(key)
        if isinstance(v, list):
            parts.extend(str(x) for x in v)
    for col in slide.get("columns") or []:
        if isinstance(col, dict):
            parts.append(str(col.get("header") or ""))
            parts.extend(str(x) for x in col.get("bullets") or [])
    return " ".join(parts).lower()


def _score(text: str, words) -> int:
    n = 0
    for w in words:
        if w and w in text:
            n += 1 + min(2, text.count(w) - 1)
    return n


def pick_illustration(slide: dict, taken=None) -> str:
    """The illustration a slide's words point at, else a stable fallback."""
    text = _blob(slide)
    taken = taken or set()
    best, best_score = None, 0
    for slug, words in ILLUSTRATIONS.items():
        s = _score(text, words)
        if s > best_score or (s == best_score and s and slug not in taken):
            best, best_score = slug, s
    if best and best_score:
        return best
    # nothing matched: rotate through the neutral set so a deck is not
    # eighteen copies of the same picture
    neutral = ["ideas", "target", "growth-analytics", "team-collaboration",
               "presentation", "charts", "goal", "marketing"]
    fresh = [s for s in neutral if s not in taken] or neutral
    seed = hashlib.sha256(text.encode("utf-8")).digest()[0]
    return fresh[seed % len(fresh)]


def pick_icon(slide: dict) -> str:
    text = _blob(slide)
    for name, words in ICON_RULES:
        if any(w in text for w in words):
            return name
    return FALLBACK_ICON


def assign(deck: dict) -> dict:
    """Give every slide its picture and its icon, in place.

    Section pages are full-bleed, so a repeated drawing there is the thing that
    makes a deck look templated. Each one takes the picture its own words point
    at; when that picture is already on the previous section, it walks the pool
    until it finds one that is neither the last section's nor already used.
    """
    taken = set()
    prev_section = None
    pool_i = 0
    for slide in deck.get("slides") or []:
        if slide.get("type") == "section":
            slug = slide.get("art")
            if not slug:
                slug = pick_illustration(slide, taken)
            if slug == prev_section or slug in taken:
                while pool_i < len(SECTION_POOL) and (
                        SECTION_POOL[pool_i] in taken or SECTION_POOL[pool_i] == prev_section):
                    pool_i += 1
                slug = SECTION_POOL[pool_i % len(SECTION_POOL)]
                pool_i += 1
            slide["art"] = slug
            taken.add(slug)
            prev_section = slug
            slide["icon"] = slide.get("icon") or pick_icon(slide)
            continue
        slug = slide.get("art") or pick_illustration(slide, taken)
        slide["art"] = slug
        taken.add(slug)
        slide["icon"] = slide.get("icon") or pick_icon(slide)
    return deck


def png_path(slug: str) -> str:
    """Absolute path of the built PNG, or the fallback if it is missing."""
    p = os.path.join(PNG_DIR, "%s.png" % slug)
    if not os.path.exists(p):
        p = os.path.join(PNG_DIR, "%s.png" % FALLBACK)
    return p


def icon_path(name: str) -> str:
    p = os.path.join(PNG_DIR, "icon-%s.png" % name)
    if not os.path.exists(p):
        p = os.path.join(PNG_DIR, "icon-%s.png" % FALLBACK_ICON)
    return p


def svg_name(slug: str) -> str:
    """The built drawing a slide uses, or the neutral fallback.

    The check is against the PNGs the app actually serves: the SVG sources are
    the build input and are not needed at runtime, so a repo that ships only
    the built art still gets its per-slide pictures.
    """
    if not re.match(r"^[a-z0-9-]+$", slug or ""):
        slug = FALLBACK
    if not os.path.exists(os.path.join(PNG_DIR, slug + ".png")):
        slug = FALLBACK
    return slug
