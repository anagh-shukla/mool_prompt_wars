"""Layer 2: Language ID, multilingual embeddings, near-duplicate detection, and clustering."""

from mool_pipeline.layer2.clustering import (
    ClusterResult,
    cluster_department_records,
    detect_near_duplicates,
)
from mool_pipeline.layer2.embeddings import (
    Embedder,
    HashingTfidfEmbedder,
    SentenceTransformerEmbedder,
    detect_language,
    get_embedder,
)

__all__ = [
    "ClusterResult",
    "Embedder",
    "HashingTfidfEmbedder",
    "SentenceTransformerEmbedder",
    "cluster_department_records",
    "detect_language",
    "detect_near_duplicates",
    "get_embedder",
]
