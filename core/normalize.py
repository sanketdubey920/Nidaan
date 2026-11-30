"""Text normalisation and domain concept lexicon mapping (FR-2)."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml
from indic_transliteration import sanscript
from indic_transliteration.sanscript import transliterate

from app.config import LEXICON_PATH

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_NON_WORD_RE = re.compile(r"[^a-z0-9\s]+")
_MULTI_SPACE_RE = re.compile(r"\s+")


@lru_cache(maxsize=4)
def load_lexicon(path: Path = LEXICON_PATH) -> dict[str, set[str]]:
    """Load concept lexicon YAML mapping concept tags to normalised tokens."""
    if not path.exists():
        return {}
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {
        str(tag).upper(): {str(tok).lower().strip() for tok in tokens}
        for tag, tokens in raw.items()
        if isinstance(tokens, list)
    }


def _collapse_phonetic(token: str) -> str:
    """Collapse common Hinglish/ITRANS spelling variants."""
    text = token.lower()
    text = text.replace("aa", "a").replace("ee", "i").replace("oo", "u")
    text = text.replace("w", "v")
    # Remove trailing schwa 'a' on long transliterated stems where helpful, keep short words
    if len(text) > 4 and text.endswith("a") and not text.endswith(("iya", "ana")):
        text = text[:-1]
    return text


def normalize_text(text: str) -> str:
    """Lowercase, transliterate Devanagari to Roman, and collapse phonetic variants."""
    if not text:
        return ""
    cleaned = text.strip()
    if _DEVANAGARI_RE.search(cleaned):
        # ITRANS maps Devanagari cleanly to ASCII; remove diacritic markers
        cleaned = transliterate(cleaned, sanscript.DEVANAGARI, sanscript.ITRANS)
    cleaned = cleaned.lower()
    cleaned = cleaned.replace("~", "").replace("^", "").replace(".", " ")
    cleaned = _NON_WORD_RE.sub(" ", cleaned)
    tokens = [_collapse_phonetic(tok) for tok in cleaned.split() if tok]
    # Ensure canonical mapping of common transliterated forms
    canonical_map = {
        "pan": "pani",
        "paani": "pani",
        "painp": "paip",
        "paipalain": "pipeline",
        "paipalin": "pipeline",
        "bijal": "bijli",
        "rash": "rashan",
        "pensh": "pension",
        "gaddh": "gaddha",
        "patrat": "patrata",
        "transafarmar": "transformer",
        "transapharmar": "transformer",
    }
    mapped = [canonical_map.get(tok, tok) for tok in tokens]
    return _MULTI_SPACE_RE.sub(" ", " ".join(mapped)).strip()


def extract_concept_tags(text: str, lexicon_path: Path = LEXICON_PATH) -> list[str]:
    """Extract sorted unique domain concept tags from raw or normalised text."""
    norm = normalize_text(text)
    if not norm:
        return []
    tokens = set(norm.split())
    lexicon = load_lexicon(lexicon_path)
    matched: list[str] = []
    for tag, vocab in lexicon.items():
        if tokens & vocab or any(v in norm for v in vocab if len(v) >= 5):
            matched.append(tag)
    return sorted(matched)
