from __future__ import annotations

import hashlib
import math
import re
from typing import List

EMBEDDING_DIM = 128
STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "to", "for", "of", "in", "on",
    "at", "by", "with", "and", "or", "can", "i", "my", "me", "do", "does", "what",
    "which", "how", "when", "where", "there", "this", "that", "from", "get",
}


def _tokenize(text: str) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in STOP_WORDS]


def embed_text(text: str) -> List[float]:
    """
    Deterministic 128-dim L2-normalized feature-hashing embedding vector.
    Runs with zero external API keys and supports cosine similarity retrieval
    (stored in PostgreSQL/pgvector or JSON).
    """
    vec = [0.0] * EMBEDDING_DIM
    tokens = _tokenize(text)
    if not tokens:
        return vec

    # Include unigrams and bigrams for richer semantic matching
    features = list(tokens) + [f"{tokens[i]}_{tokens[i+1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:2], "big") % EMBEDDING_DIM
        sign = 1.0 if (digest[2] % 2 == 0) else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [round(v / norm, 6) for v in vec]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))
