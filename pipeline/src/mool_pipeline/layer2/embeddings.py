"""Offline language detection and batched multilingual embeddings."""

from __future__ import annotations

import os
import re
from typing import Protocol

import numpy as np
from lingua import Language, LanguageDetectorBuilder
from numpy.typing import NDArray
from sklearn.feature_extraction.text import HashingVectorizer

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_LINGUA_DETECTOR = LanguageDetectorBuilder.from_languages(
    Language.ENGLISH,
    Language.HINDI,
).build()


def detect_language(text: str) -> str:
    """Detect whether text is Hindi ('hi'), English ('en'), or Hinglish ('hi-Latn')."""
    if not text.strip():
        return "en"
    if _DEVANAGARI_RE.search(text):
        return "hi"
    detected = _LINGUA_DETECTOR.detect_language_of(text)
    if detected == Language.HINDI:
        return "hi"
    return "en"


class Embedder(Protocol):
    """Protocol for text embedding backends outputting 1024-d normalized vectors."""

    def encode(self, texts: list[str], batch_size: int = 32) -> NDArray[np.float32]:
        """Encode texts into L2-normalized (N, 1024) float32 embeddings."""
        ...


def _pad_and_normalize(vectors: NDArray[np.float32], target_dim: int = 1024) -> NDArray[np.float32]:
    if vectors.shape[0] == 0:
        return np.zeros((0, target_dim), dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1.0, norms)
    normed = (vectors / norms).astype(np.float32)
    if normed.shape[1] == target_dim:
        return normed
    if normed.shape[1] > target_dim:
        return normed[:, :target_dim]
    padded = np.zeros((normed.shape[0], target_dim), dtype=np.float32)
    padded[:, : normed.shape[1]] = normed
    return padded


class SentenceTransformerEmbedder:
    """CPU-friendly batched SentenceTransformer embedder (bge-m3 or multilingual-e5-small)."""

    def __init__(self, model_name: str = "BAAI/bge-m3") -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self._model = SentenceTransformer(model_name, device="cpu")

    def encode(self, texts: list[str], batch_size: int = 32) -> NDArray[np.float32]:
        """Encode texts in batches and pad/normalize to 1024 dims."""
        if not texts:
            return np.zeros((0, 1024), dtype=np.float32)
        prefixed = (
            [f"passage: {t}" for t in texts]
            if "e5" in self.model_name.lower()
            else texts
        )
        raw = self._model.encode(
            prefixed,
            batch_size=batch_size,
            show_progress_bar=False,
            normalize_embeddings=True,
        )
        arr = np.asarray(raw, dtype=np.float32)
        return _pad_and_normalize(arr, target_dim=1024)


class HashingTfidfEmbedder:
    """Fast deterministic char-ngram hashing embedder for lightweight tests and fallback."""

    def __init__(self, dim: int = 1024) -> None:
        self._dim = dim
        self._vec = HashingVectorizer(
            n_features=dim,
            analyzer="char_wb",
            ngram_range=(3, 5),
            alternate_sign=False,
            norm="l2",
        )

    def encode(self, texts: list[str], batch_size: int = 32) -> NDArray[np.float32]:
        """Encode texts deterministically into L2-normalized 1024-d vectors."""
        if not texts:
            return np.zeros((0, self._dim), dtype=np.float32)
        mat = self._vec.transform(texts).toarray().astype(np.float32)
        return _pad_and_normalize(mat, target_dim=self._dim)


def get_embedder(backend: str | None = None, model_name: str | None = None) -> Embedder:
    """Factory returning the configured embedder backend."""
    chosen = backend or os.environ.get("MOOL_EMBEDDER_BACKEND", "sentence_transformer")
    if chosen == "hashing":
        return HashingTfidfEmbedder()
    model = model_name or os.environ.get("MOOL_EMBEDDING_MODEL", "BAAI/bge-m3")
    return SentenceTransformerEmbedder(model_name=model)
