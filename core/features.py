"""Feature extraction backends for NIDAAN (FR-2).

Provides an abstract EmbeddingBackend interface and a default TF-IDF character
n-gram + double-weighted concept-tag backend with zero runtime model downloads.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import cast

import numpy as np
from numpy.typing import NDArray
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize as sk_normalize

from app.config import CHAR_NGRAM_RANGE, CONCEPT_TAG_WEIGHT
from core.normalize import extract_concept_tags, normalize_text


class EmbeddingBackend(ABC):
    """Abstract interface for text vectorisation backends."""

    @abstractmethod
    def fit_transform(self, texts: list[str]) -> NDArray[np.float32]:
        """Fit on corpus texts and return L2-normalised feature matrix."""

    @abstractmethod
    def transform(self, texts: list[str]) -> NDArray[np.float32]:
        """Transform new texts into L2-normalised feature matrix."""


class TfidfConceptBackend(EmbeddingBackend):
    """TF-IDF over character n-grams (2-5) plus double-weighted concept tags."""

    def __init__(
        self,
        ngram_range: tuple[int, int] = CHAR_NGRAM_RANGE,
        concept_weight: float = CONCEPT_TAG_WEIGHT,
    ) -> None:
        self.concept_weight = concept_weight
        self._char_vec = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=ngram_range,
            min_df=1,
            sublinear_tf=True,
        )
        self._tag_vec = TfidfVectorizer(
            analyzer="word",
            lowercase=False,
            token_pattern=r"[A-Z0-9_]+",
            min_df=1,
        )
        self._fitted = False

    def _prepare(self, texts: list[str]) -> tuple[list[str], list[str]]:
        """Normalise texts and extract concept-tag strings."""
        norm_texts = [normalize_text(t) for t in texts]
        tag_strings = [" ".join(extract_concept_tags(t)) for t in texts]
        return norm_texts, tag_strings

    def fit_transform(self, texts: list[str]) -> NDArray[np.float32]:
        """Fit vectorisers on corpus and return L2-normalised dense matrix."""
        if not texts:
            self._fitted = True
            return np.zeros((0, 1), dtype=np.float32)
        norm_texts, tag_strings = self._prepare(texts)
        char_mat = self._char_vec.fit_transform(norm_texts).toarray()
        tag_mat = self._tag_vec.fit_transform(tag_strings).toarray()
        combined = np.hstack([char_mat, tag_mat * self.concept_weight])
        self._fitted = True
        return cast(
            NDArray[np.float32], sk_normalize(combined, norm="l2").astype(np.float32)
        )

    def transform(self, texts: list[str]) -> NDArray[np.float32]:
        """Transform unseen texts using fitted vectorisers."""
        if not self._fitted:
            raise RuntimeError("TfidfConceptBackend must be fitted before transform().")
        if not texts:
            return np.zeros((0, 1), dtype=np.float32)
        norm_texts, tag_strings = self._prepare(texts)
        char_mat = self._char_vec.transform(norm_texts).toarray()
        tag_mat = self._tag_vec.transform(tag_strings).toarray()
        combined = np.hstack([char_mat, tag_mat * self.concept_weight])
        return cast(
            NDArray[np.float32], sk_normalize(combined, norm="l2").astype(np.float32)
        )


def cosine_similarity_pair(
    vec_a: NDArray[np.float32], vec_b: NDArray[np.float32]
) -> float:
    """Compute cosine similarity between two L2-normalised vectors."""
    denom = float(np.linalg.norm(vec_a) * np.linalg.norm(vec_b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / denom)
