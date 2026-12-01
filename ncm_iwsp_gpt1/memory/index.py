"""Lexical index. BM25 is required. A sentence embedder is optional and local."""

from __future__ import annotations

import math
import re

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall((text or "").lower())


def _cosine(left, right) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = 0.0
    left_norm = 0.0
    right_norm = 0.0
    for a_val, b_val in zip(left, right):
        dot += float(a_val) * float(b_val)
        left_norm += float(a_val) * float(a_val)
        right_norm += float(b_val) * float(b_val)
    if left_norm <= 0.0 or right_norm <= 0.0:
        return 0.0
    return dot / math.sqrt(left_norm * right_norm)


def bm25_scores(query: str, documents: list[list[str]], *, k1: float = 1.5, b: float = 0.75) -> list[float]:
    """Okapi BM25 over already-tokenized documents."""
    tokens = tokenize(query)
    if not documents:
        return []
    if not tokens:
        return [0.0] * len(documents)
    doc_count = len(documents)
    lengths = [len(doc) for doc in documents]
    avgdl = (sum(lengths) / float(doc_count)) if doc_count else 0.0
    df = {}
    for doc in documents:
        for term in set(doc):
            df[term] = df.get(term, 0) + 1
    scores = []
    for doc, length in zip(documents, lengths):
        counts = {}
        for term in doc:
            counts[term] = counts.get(term, 0) + 1
        score = 0.0
        for term in tokens:
            if term not in counts or avgdl <= 0.0:
                continue
            freq = counts[term]
            idf = math.log(1.0 + (doc_count - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5))
            denom = freq + k1 * (1.0 - b + b * (length / avgdl))
            score += idf * (freq * (k1 + 1.0)) / denom
        scores.append(score)
    return scores


def blend_scores(lexical: list[float], semantic: list[float] | None) -> list[float]:
    if not semantic:
        return list(lexical)
    peak = max(lexical) if lexical else 0.0
    blended = []
    for index, lexical_score in enumerate(lexical):
        scaled = (lexical_score / peak) if peak > 0.0 else 0.0
        extra = semantic[index] if index < len(semantic) else 0.0
        blended.append(scaled + float(extra))
    return blended


def semantic_scores(query: str, texts: list[str], embedder) -> list[float] | None:
    if embedder is None or not texts:
        return None
    encode = getattr(embedder, "encode", None)
    if encode is None:
        return None
    vectors = encode(list(texts))
    query_vec = encode([query])
    if not vectors or not query_vec:
        return None
    return [_cosine(query_vec[0], vec) for vec in vectors]
