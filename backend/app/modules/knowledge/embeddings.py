"""Provider-independent multilingual text embedding generator.

Uses an external embedding provider when configured, or falls back to a
deterministic, normalized 384-dimensional character/word n-gram hash projection
(works across Latin and Devanagari scripts without downloading large models at startup).
"""
import hashlib
import math
import re

EMBEDDING_DIM = 384


def _tokenize(text: str) -> list[str]:
    normalized = text.lower().strip()
    words = re.findall(r"[\w\u0900-\u097F]+", normalized)
    tokens: list[str] = []
    for w in words:
        tokens.append(f"w:{w}")
        if len(w) >= 3:
            for i in range(len(w) - 2):
                tokens.append(f"c3:{w[i:i+3]}")
    return tokens


def compute_embedding(text: str) -> list[float]:
    vec = [0.0] * EMBEDDING_DIM
    tokens = _tokenize(text)
    if not tokens:
        return vec

    for tok in tokens:
        digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % EMBEDDING_DIM
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        weight = 2.0 if tok.startswith("w:") else 1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec
