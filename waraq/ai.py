"""Gemini access for deck generation.

Design rules:
* the key comes from the environment (GEMINI_API_KEY) and is never written,
  printed or logged;
* the model returns the same JSON shape validate_deck() already accepts;
* anything unexpected - no key, network error, bad JSON, failed validation -
  returns None so the caller falls back to the template planner.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

PRIMARY_MODEL = "gemini-3.1-flash-lite"
FALLBACK_MODEL = "gemini-flash-latest"
DEFAULT_BASE = "https://generativelanguage.googleapis.com/v1beta"
TIMEOUT = 60

LANG_NAME = {"en": "English", "fr": "French", "ar": "Arabic"}

# Kept for diagnostics only. Never contains the key.
LAST_ERROR: str | None = None


class AIError(RuntimeError):
    pass


def api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY") or "").strip()


def available() -> bool:
    return bool(api_key())


def _base() -> str:
    # WARAQ_GEMINI_BASE exists so the call path can be tested against a local
    # stub server; it defaults to the real API and is not needed in production.
    return (os.environ.get("WARAQ_GEMINI_BASE") or DEFAULT_BASE).rstrip("/")


BRIEF_LIMIT = 4000


def clean_brief(brief: str | None) -> str:
    """The user's own instructions, whitespace collapsed and length capped."""
    text = re.sub(r"[ \t]+", " ", (brief or "").replace("\r", "")).strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text[:BRIEF_LIMIT]


def build_prompt(topic: str, lang: str, length: str, n_slides: int,
                 brief: str = "") -> str:
    language = LANG_NAME.get(lang, "English")
    brief = clean_brief(brief)
    governing = ""
    if brief:
        governing = f"""
BRIEF - the user's own instructions for this deck. They outrank your defaults:
{brief}

How to follow the brief:
* If it names sections or parts, use exactly those, in that order, as the slide headings and agenda items. Do not add sections it does not ask for and do not drop one it names.
* If it names an audience, a purpose or a tone, write every string for that audience in that tone.
* If it sets a number of slides, respect it (the deck must still open with one title slide and end with one closing slide).
* If it gives facts, figures, names or wording to include, use them as given and do not contradict them.
* If it says what to leave out, leave it out.
* Where the brief is silent, your defaults below still apply.
"""
    return f"""You are a presentation writer. Build a slide deck for the topic below.

TOPIC: {topic}
LANGUAGE: {language}. Every single string you return must be written in {language}. Do not mix languages, do not add English glosses.
SLIDES: {n_slides} including the title and the closing slide.
{governing}
Return ONLY a JSON object, no markdown, no commentary, in exactly this shape:

{{
  "title": "short deck title",
  "slides": [
    {{"type": "title", "kicker": "one or two words", "title": "the deck title", "subtitle": "one line"}},
    {{"type": "agenda", "title": "Agenda", "items": ["...", "..."]}},
    {{"type": "section", "number": "01", "title": "part title", "subtitle": "one line"}},
    {{"type": "bullets", "kicker": "part label", "title": "slide heading", "bullets": ["...", "...", "..."]}},
    {{"type": "two-column", "title": "slide heading", "columns": [
        {{"header": "left heading", "bullets": ["...", "..."]}},
        {{"header": "right heading", "bullets": ["...", "..."]}}]}},
    {{"type": "quote", "text": "one sentence worth pausing on", "label": "key idea"}},
    {{"type": "stat", "value": "3", "label": "what the number counts", "note": "one line"}},
    {{"type": "closing", "title": "thank you in {language}", "subtitle": "one line"}}
  ]
}}

Rules:
1. Use 3 to 4 bullets per list, each under 90 characters, written as short statements, not sentences with sources.
2. Content must be specific to the topic: real ideas, real trade-offs, real practice. No filler like "it is important".
3. NEVER invent statistics, dates, prices, names of studies, or citations. If you are not certain of a figure, do not use a number at all. Prefer zero "stat" slides over a made-up one.
4. Never attribute a quote to a real person. The "quote" slide is your own framing sentence, no author.
5. Start with exactly one "title" slide, put the "agenda" second, end with exactly one "closing" slide.
6. Use a "section" slide only when it separates two parts of the deck.
7. Keep the deck coherent: the agenda items must match the slide headings that follow.
"""


def _request(url: str, payload: dict, key: str) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": key,   # header, not a query param: stays out of URLs
        },
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_text(response: dict) -> str:
    candidates = response.get("candidates") or []
    if not candidates:
        raise AIError("no candidates in response")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(p.get("text", "") for p in parts).strip()
    if not text:
        raise AIError("empty response text")
    return text


def _parse_json(text: str) -> dict:
    text = text.strip()
    # tolerate a fenced block even though responseMimeType should prevent it
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise AIError("no JSON object in response")
    return json.loads(text[start:end + 1])


def _is_missing_model(exc: urllib.error.HTTPError) -> bool:
    if exc.code == 404:
        return True
    try:
        body = exc.read().decode("utf-8", "ignore").lower()
    except Exception:
        return False
    return exc.code == 400 and ("not found" in body or "not supported" in body)


def call_model(prompt: str, key: str) -> dict:
    """Try the primary model, then the fallback on a missing-model error."""
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.75,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json",
        },
    }
    last: Exception | None = None
    for model in (PRIMARY_MODEL, FALLBACK_MODEL):
        url = f"{_base()}/models/{model}:generateContent"
        try:
            return _request(url, payload, key)
        except urllib.error.HTTPError as exc:
            last = exc
            if _is_missing_model(exc):
                continue
            raise AIError(f"HTTP {exc.code} from {model}") from None
        except urllib.error.URLError as exc:
            raise AIError(f"network error: {exc.reason}") from None
    raise AIError(f"no usable model ({last})")


def generate_deck(topic: str, lang: str, length: str, n_slides: int,
                  brief: str = "") -> dict | None:
    """Return a validated deck dict, or None to use the templates."""
    global LAST_ERROR
    key = api_key()
    if not key:
        LAST_ERROR = "no GEMINI_API_KEY set"
        return None

    prompt = build_prompt(topic, lang, length, n_slides, brief)
    try:
        response = call_model(prompt, key)
        raw = _parse_json(_extract_text(response))
    except AIError as exc:
        LAST_ERROR = str(exc)
        return None
    except Exception as exc:                      # malformed JSON, timeouts, ...
        LAST_ERROR = f"{type(exc).__name__}: {exc}"
        return None

    from .engine import validate_deck          # local import avoids a cycle

    try:
        raw.setdefault("lang", lang)
        raw.setdefault("title", topic)
        deck = validate_deck(raw)
    except Exception as exc:
        LAST_ERROR = f"validation failed: {exc}"
        return None

    LAST_ERROR = None
    return deck
