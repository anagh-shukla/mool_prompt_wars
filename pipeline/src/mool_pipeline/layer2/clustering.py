"""Layer 2 near-duplicate detection, UMAP+HDBSCAN clustering, c-TF-IDF labels."""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from datasketch import MinHash, MinHashLSH
from numpy.typing import NDArray
from sklearn.cluster import HDBSCAN
from sklearn.feature_extraction.text import CountVectorizer

from mool_pipeline.layer1.repeats import Layer1Record


@dataclass(frozen=True)
class ClusterResult:
    """A candidate grievance cluster surfaced for officer review."""

    cluster_id: str
    department: str
    district: str
    label_en: str
    label_hi: str
    member_ids: list[str]
    member_similarities: dict[str, float]
    centroid: list[float]
    complaint_count: int
    repeat_rate: float
    urgency_score: float


def _tokenize_shingles(text: str) -> set[str]:
    cleaned = re.sub(r"[^\w\u0900-\u097F\s]", " ", text.lower())
    words = [w for w in cleaned.split() if len(w) > 1]
    if len(words) < 3:
        return set(words)
    return {" ".join(words[i : i + 3]) for i in range(len(words) - 2)}


def detect_near_duplicates(
    records: list[Layer1Record],
    embeddings: NDArray[np.float32],
    jaccard_threshold: float = 0.75,
    cosine_threshold: float = 0.90,
    num_perm: int = 64,
) -> list[tuple[str, str, float]]:
    """Find near-duplicate complaint pairs using MinHash LSH + embedding cosine."""
    if len(records) < 2:
        return []

    lsh = MinHashLSH(threshold=jaccard_threshold, num_perm=num_perm)
    minhashes: list[MinHash] = []
    for idx, rec in enumerate(records):
        mh = MinHash(num_perm=num_perm)
        for shingle in _tokenize_shingles(rec.grievance.description_redacted):
            mh.update(shingle.encode("utf-8"))
        minhashes.append(mh)
        lsh.insert(str(idx), mh)

    pairs: list[tuple[str, str, float]] = []
    seen: set[tuple[int, int]] = set()
    for i, mh in enumerate(minhashes):
        candidates = lsh.query(mh)
        for cand_str in candidates:
            j = int(cand_str)
            if j <= i or (i, j) in seen:
                continue
            seen.add((i, j))
            cos_sim = float(np.dot(embeddings[i], embeddings[j]))
            if cos_sim >= cosine_threshold:
                pairs.append(
                    (
                        records[i].grievance.complaint_id,
                        records[j].grievance.complaint_id,
                        round(cos_sim, 4),
                    )
                )
    return pairs


def _extract_ctfidf_labels(
    cluster_docs: dict[int, list[str]],
    top_k: int = 3,
) -> dict[int, str]:
    """Extract top c-TF-IDF keyphrases per cluster."""
    if not cluster_docs:
        return {}
    cids = sorted(cluster_docs.keys())
    joined = [" ".join(cluster_docs[c]) for c in cids]
    vec = CountVectorizer(max_features=2000, ngram_range=(1, 2), min_df=1)
    tf = vec.fit_transform(joined).toarray().astype(np.float64)
    vocab = vec.get_feature_names_out()
    total_per_class = np.maximum(tf.sum(axis=1, keepdims=True), 1.0)
    tf_norm = tf / total_per_class
    df_sum = np.maximum(tf.sum(axis=0, keepdims=True), 1.0)
    avg_samples = tf.sum() / max(len(cids), 1)
    idf = np.log1p(avg_samples / df_sum)
    scores = tf_norm * idf

    labels: dict[int, str] = {}
    for row_idx, cid in enumerate(cids):
        top_indices = np.argsort(scores[row_idx])[::-1][:top_k]
        terms = [str(vocab[i]) for i in top_indices if scores[row_idx][i] > 0]
        labels[cid] = ", ".join(terms) if terms else f"Cluster {cid}"
    return labels


def _match_or_create_cluster_id(
    department: str,
    centroid: NDArray[np.float32],
    prior_centroids: dict[str, NDArray[np.float32]],
    threshold: float = 0.82,
) -> str:
    best_id: str | None = None
    best_sim = -1.0
    for cid, prev_vec in prior_centroids.items():
        if not cid.startswith(f"CLU-{department[:3].upper()}"):
            continue
        sim = float(np.dot(centroid, prev_vec))
        if sim > best_sim:
            best_sim = sim
            best_id = cid
    if best_id is not None and best_sim >= threshold:
        return best_id
    digest = hashlib.sha256(centroid.tobytes()).hexdigest()[:8].upper()
    return f"CLU-{department[:3].upper()}-{digest}"


def cluster_department_records(
    department: str,
    records: list[Layer1Record],
    embeddings: NDArray[np.float32],
    min_cluster_size: int = 12,
    umap_n_neighbors: int = 15,
    umap_n_components: int = 5,
    prior_centroids: dict[str, NDArray[np.float32]] | None = None,
    centroid_threshold: float = 0.82,
) -> list[ClusterResult]:
    """Cluster a single department's grievances with UMAP+HDBSCAN and c-TF-IDF."""
    n = len(records)
    if n < max(min_cluster_size, 5):
        return []

    reduced = embeddings
    if n > umap_n_neighbors + 2 and n > umap_n_components + 2:
        from umap import UMAP  # type: ignore[attr-defined]

        reducer = UMAP(  # type: ignore[no-untyped-call]
            n_neighbors=min(umap_n_neighbors, n - 1),
            n_components=min(umap_n_components, n - 2),
            metric="cosine",
            random_state=42,
        )
        reduced = np.asarray(
            reducer.fit_transform(embeddings),  # type: ignore[no-untyped-call]
            dtype=np.float32,
        )

    clusterer = HDBSCAN(
        min_cluster_size=min_cluster_size,
        metric="euclidean",
        allow_single_cluster=True,
    )
    raw_labels = clusterer.fit_predict(reduced)

    grouped_indices: dict[int, list[int]] = defaultdict(list)
    for idx, lbl in enumerate(raw_labels):
        if int(lbl) >= 0:
            grouped_indices[int(lbl)].append(idx)

    if not grouped_indices:
        return []

    docs_by_cluster = {
        cid: [records[i].grievance.description_redacted for i in idxs]
        for cid, idxs in grouped_indices.items()
    }
    ctfidf = _extract_ctfidf_labels(docs_by_cluster)
    priors = prior_centroids or {}

    results: list[ClusterResult] = []
    for cid, idxs in grouped_indices.items():
        if len(idxs) < 5:
            continue
        sub_emb = embeddings[idxs]
        centroid_raw = sub_emb.mean(axis=0)
        norm = float(np.linalg.norm(centroid_raw))
        centroid = (centroid_raw / norm if norm > 0 else centroid_raw).astype(np.float32)

        cluster_id = _match_or_create_cluster_id(
            department, centroid, priors, threshold=centroid_threshold
        )
        priors[cluster_id] = centroid

        member_ids = [records[i].grievance.complaint_id for i in idxs]
        member_sims = {
            records[i].grievance.complaint_id: round(float(np.dot(embeddings[i], centroid)), 4)
            for i in idxs
        }
        districts = Counter(records[i].grievance.district for i in idxs)
        top_district = districts.most_common(1)[0][0]
        categories = Counter(records[i].grievance.category for i in idxs)
        top_category = categories.most_common(1)[0][0]

        repeats = sum(
            1
            for i in idxs
            if records[i].is_repeat_window or records[i].is_repeat_after_closure
        )
        repeat_rate = round(repeats / len(idxs), 4)
        urgency = round((len(idxs) / max(n, 1)) * 0.4 + repeat_rate * 0.6, 4)

        keywords = ctfidf.get(cid, top_category)
        label_en = f"{top_category}: {keywords}"[:235]
        label_hi = f"{top_category} ({keywords})"[:235]

        results.append(
            ClusterResult(
                cluster_id=cluster_id,
                department=department,
                district=top_district,
                label_en=label_en,
                label_hi=label_hi,
                member_ids=member_ids,
                member_similarities=member_sims,
                centroid=centroid.tolist(),
                complaint_count=len(idxs),
                repeat_rate=repeat_rate,
                urgency_score=urgency,
            )
        )

    results.sort(key=lambda c: c.urgency_score, reverse=True)
    return results
