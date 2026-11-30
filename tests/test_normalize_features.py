"""Tests for text normalisation, lexicon concept tags, and feature backend (FR-2)."""

from __future__ import annotations

import numpy as np
import pytest

from core.features import TfidfConceptBackend, cosine_similarity_pair
from core.normalize import extract_concept_tags, normalize_text


def test_cross_script_water_equivalence() -> None:
    for variant in ("pani", "paani", "पानी"):
        tags = extract_concept_tags(variant)
        assert "WATER" in tags
    assert normalize_text("paani") == normalize_text("pani")


@pytest.mark.parametrize(
    ("text", "expected_tag"),
    [
        ("water supply", "WATER"),
        ("peene ka jal", "WATER"),
        ("main pipeline burst", "PIPELINE"),
        ("paip likaj ho raha hai", "PIPELINE"),
        ("paip line tuti hai", "PIPELINE"),
        ("pani nahi aa raha", "NO_SUPPLY"),
        ("tap supply band hai", "NO_SUPPLY"),
        ("send water tanker", "TANKER"),
        ("tenkar bhejo", "TANKER"),
        ("borewell pump failed", "PUMP"),
        ("motor pamp kharab", "PUMP"),
        ("transformer overload", "TRANSFORMER"),
        ("ट्रांसफार्मर जल गया", "TRANSFORMER"),
        ("bijli cut every evening", "POWER_CUT"),
        ("बिजली कटौती हो रही है", "POWER_CUT"),
        ("big pothole on road", "POTHOLE"),
        ("sadak par gaddha", "POTHOLE"),
        ("ration card gehu", "RATION"),
        ("राशन डीलर", "RATION"),
        ("widow pension kist", "PENSION"),
        ("patrata niyam unclear", "ELIGIBILITY"),
        ("sewer gutter overflow", "SEWAGE"),
        ("dengue malaria fogging", "HEALTH"),
    ],
)
def test_lexicon_concept_tags_20_plus(text: str, expected_tag: str) -> None:
    tags = extract_concept_tags(text)
    assert expected_tag in tags


def test_tfidf_concept_backend_fit_and_transform() -> None:
    backend = TfidfConceptBackend()
    corpus = [
        "Main water pipeline broken in ward 1",
        "पाइपलाइन फूटने से पानी नहीं आ रहा",
        "Transformer overload causing power cut",
    ]
    mat = backend.fit_transform(corpus)
    assert mat.shape[0] == 3
    q = backend.transform(["paani ki pipeline tuti hai"])
    sim_water = cosine_similarity_pair(q[0], mat[0])
    sim_power = cosine_similarity_pair(q[0], mat[2])
    assert sim_water > sim_power
    assert np.isclose(np.linalg.norm(mat[0]), 1.0, atol=1e-4)
