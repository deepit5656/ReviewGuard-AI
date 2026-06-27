"""
Near-duplicate review detection using TF-IDF cosine similarity.

Approach:
  Compute pairwise cosine similarity between all reviews in a batch.
  Flag any review with similarity > threshold to any other as a near-duplicate.
  Group duplicates into clusters using a greedy union-find algorithm.

This is efficient for moderate batch sizes (up to a few thousand reviews)
because sklearn's TF-IDF + sparse matrix multiplication is vectorised in C.
For very large datasets (100k+), an approximate nearest-neighbour approach
such as Annoy or FAISS would be preferred — left as a future enhancement.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)


@dataclass
class DuplicateResult:
    """Result for a single review's duplicate check."""
    is_duplicate: bool
    max_similarity: float       # Highest cosine similarity to any other review
    similar_to_indices: List[int]  # Indices of near-duplicate reviews


class DuplicateDetector:
    """
    Detects near-duplicate reviews within a batch using cosine similarity.
    """

    DEFAULT_THRESHOLD = 0.80  # Reviews above this are considered near-duplicates

    def __init__(self, threshold: float = DEFAULT_THRESHOLD) -> None:
        self.threshold = threshold
        self._vectorizer = TfidfVectorizer(
            analyzer="word",
            ngram_range=(1, 2),
            max_features=10_000,
            sublinear_tf=True,
        )

    def detect_batch(self, reviews: List[str]) -> Tuple[List[DuplicateResult], int]:
        """
        Detect near-duplicates across a list of reviews.

        Returns:
            (results, num_clusters) where results[i] describes review i's
            duplicate status, and num_clusters is the number of unique
            near-duplicate groups found.
        """
        if len(reviews) < 2:
            results = [DuplicateResult(False, 0.0, []) for _ in reviews]
            return results, 0

        try:
            tfidf_matrix = self._vectorizer.fit_transform(reviews)
            sim_matrix = cosine_similarity(tfidf_matrix, dense_output=False)
        except Exception as e:
            logger.warning("Duplicate detection failed: %s", e)
            return [DuplicateResult(False, 0.0, []) for _ in reviews], 0

        n = len(reviews)
        results: List[DuplicateResult] = []

        for i in range(n):
            row = sim_matrix.getrow(i).toarray()[0]
            # Exclude self-similarity
            row[i] = 0.0
            similar = [j for j in range(n) if j != i and row[j] >= self.threshold]
            max_sim = float(np.max(row))
            results.append(DuplicateResult(
                is_duplicate=bool(similar),
                max_similarity=round(max_sim, 4),
                similar_to_indices=similar,
            ))

        num_clusters = self._count_clusters(results, n)
        logger.info(
            "Duplicate detection: %d/%d reviews flagged, %d clusters",
            sum(r.is_duplicate for r in results), n, num_clusters
        )
        return results, num_clusters

    def check_single(self, review: str, corpus: List[str]) -> DuplicateResult:
        """
        Check if a single review is a near-duplicate of any review in corpus.
        Used for real-time single-review prediction.
        """
        if not corpus:
            return DuplicateResult(False, 0.0, [])

        try:
            all_texts = corpus + [review]
            tfidf_matrix = self._vectorizer.fit_transform(all_texts)
            review_vec = tfidf_matrix[-1]
            corpus_matrix = tfidf_matrix[:-1]
            sims = cosine_similarity(review_vec, corpus_matrix)[0]
            max_sim = float(np.max(sims))
            similar = [i for i, s in enumerate(sims) if s >= self.threshold]
            return DuplicateResult(
                is_duplicate=bool(similar),
                max_similarity=round(max_sim, 4),
                similar_to_indices=similar,
            )
        except Exception as e:
            logger.warning("Single duplicate check failed: %s", e)
            return DuplicateResult(False, 0.0, [])

    def _count_clusters(self, results: List[DuplicateResult], n: int) -> int:
        """Count distinct near-duplicate clusters using union-find."""
        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(x: int, y: int) -> None:
            parent[find(x)] = find(y)

        for i, result in enumerate(results):
            for j in result.similar_to_indices:
                union(i, j)

        # Count groups that have more than 1 member
        groups: Dict[int, Set[int]] = {}
        for i in range(n):
            root = find(i)
            groups.setdefault(root, set()).add(i)

        return sum(1 for g in groups.values() if len(g) > 1)
