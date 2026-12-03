"""
GridGuard AI - BM25Okapi Sparse Keyword Retriever (Sprint 3)
Student 4: AI Engineer 2 (RAG Assistant & Anomaly Detection)
Lane 2: AI Service (RAG & Stream)

Builds an in-memory BM25Okapi inverted keyword index over manual chunks for exact
fault code (e.g., F-012, 87T, 50BF, SF6) and OEM model number (e.g., 8DA10, SM6,
REL670, PASS M00) retrieval with sub-20ms query latency across 10,000+ chunks.
"""

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Union
import numpy as np
from pydantic import BaseModel, Field
from rank_bm25 import BM25Okapi

from .chunker import ManualChunk


# Matches alphanumeric codes with optional '-', '/', '.', '_' (e.g. F-012, 50/51N, IEC-61850, 8DA10)
COMPOUND_TOKEN_RE = re.compile(r"[A-Za-z0-9]+(?:[-/.][A-Za-z0-9]+)*")
SUBTOKEN_SPLIT_RE = re.compile(r"[-/.]+")


def tokenize_technical_text(text: str) -> List[str]:
    """
    Domain-aware technical tokenizer for substation manuals.
    Emits exact compound fault codes/models (e.g., 'f-012', '8da10', '50/51n', 'iec-61850')
    AND split component sub-tokens ('f', '012', '50', '51n') so exact and normalized
    keyword queries both match reliably.
    """
    if not text:
        return []

    tokens: List[str] = []
    for match in COMPOUND_TOKEN_RE.findall(text.lower()):
        tokens.append(match)
        if any(sep in match for sep in ("-", "/", ".")):
            parts = [p for p in SUBTOKEN_SPLIT_RE.split(match) if p]
            if len(parts) > 1:
                tokens.extend(parts)
                # Also index joined form (e.g. 'f-012' -> 'f012') for fault code resilience
                joined = "".join(parts)
                if joined != match:
                    tokens.append(joined)
    return tokens


class BM25SearchResult(BaseModel):
    """Ranked keyword search result returned by BM25Retriever."""

    chunk_id: str
    text: str
    score: float
    rank: int = Field(..., ge=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class BM25Retriever:
    """
    High-speed BM25Okapi sparse retriever with pre-indexed metadata filters
    and O(N) NumPy top-k selection via argpartition.
    """

    FILTERABLE_FIELDS = ("manual_id", "filename", "document_name", "manufacturer", "asset_type", "page_num")

    def __init__(self, chunks: Optional[Sequence[Union[ManualChunk, Dict[str, Any]]]] = None):
        self._chunks: List[Dict[str, Any]] = []
        self._tokenized_corpus: List[List[str]] = []
        self._chunk_id_to_idx: Dict[str, int] = {}
        self._meta_index: Dict[str, Dict[Any, Set[int]]] = {
            field: {} for field in self.FILTERABLE_FIELDS
        }
        self._bm25: Optional[BM25Okapi] = None

        if chunks:
            self.build_index(chunks)

    @staticmethod
    def _normalize_chunk(chunk: Union[ManualChunk, Dict[str, Any]]) -> Dict[str, Any]:
        if isinstance(chunk, ManualChunk):
            return {
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "metadata": dict(chunk.metadata),
            }
        if isinstance(chunk, dict):
            cid = str(chunk.get("chunk_id", "")).strip()
            text = str(chunk.get("text") or chunk.get("chunk_text") or "").strip()
            meta = dict(chunk.get("metadata") or {})
            if not cid or not text:
                raise ValueError("Each chunk dictionary must contain non-empty 'chunk_id' and 'text'.")
            return {"chunk_id": cid, "text": text, "metadata": meta}
        raise TypeError(f"Unsupported chunk type: {type(chunk)}")

    def _rebuild_bm25_and_meta_index(self) -> None:
        self._chunk_id_to_idx = {}
        self._meta_index = {field: {} for field in self.FILTERABLE_FIELDS}

        for idx, item in enumerate(self._chunks):
            self._chunk_id_to_idx[item["chunk_id"]] = idx
            meta = item["metadata"]
            for field in self.FILTERABLE_FIELDS:
                if field in meta and meta[field] is not None:
                    val = meta[field]
                    self._meta_index[field].setdefault(val, set()).add(idx)

        if self._tokenized_corpus:
            self._bm25 = BM25Okapi(self._tokenized_corpus)
        else:
            self._bm25 = None

    def build_index(self, chunks: Sequence[Union[ManualChunk, Dict[str, Any]]]) -> int:
        """Build or replace the BM25Okapi index from a sequence of chunks."""
        self._chunks = []
        self._tokenized_corpus = []

        seen_ids: Set[str] = set()
        for raw_chunk in chunks:
            norm = self._normalize_chunk(raw_chunk)
            cid = norm["chunk_id"]
            if cid in seen_ids:
                # Replace existing entry deterministically
                existing_idx = next(i for i, c in enumerate(self._chunks) if c["chunk_id"] == cid)
                self._chunks[existing_idx] = norm
                self._tokenized_corpus[existing_idx] = tokenize_technical_text(norm["text"])
            else:
                seen_ids.add(cid)
                self._chunks.append(norm)
                self._tokenized_corpus.append(tokenize_technical_text(norm["text"]))

        self._rebuild_bm25_and_meta_index()
        return len(self._chunks)

    def add_chunks(self, chunks: Sequence[Union[ManualChunk, Dict[str, Any]]]) -> int:
        """Upsert additional chunks into the corpus and refresh the BM25 index."""
        if not chunks:
            return 0

        added_or_updated = 0
        for raw_chunk in chunks:
            norm = self._normalize_chunk(raw_chunk)
            cid = norm["chunk_id"]
            tokens = tokenize_technical_text(norm["text"])

            if cid in self._chunk_id_to_idx:
                idx = self._chunk_id_to_idx[cid]
                self._chunks[idx] = norm
                self._tokenized_corpus[idx] = tokens
            else:
                self._chunks.append(norm)
                self._tokenized_corpus.append(tokens)
            added_or_updated += 1

        self._rebuild_bm25_and_meta_index()
        return added_or_updated

    def delete_by_manual_id(self, manual_id: str) -> int:
        """Remove all chunks belonging to a manual_id from the BM25 index."""
        target = manual_id.strip()
        keep_indices = [
            i for i, c in enumerate(self._chunks)
            if c["metadata"].get("manual_id") != target
        ]
        removed = len(self._chunks) - len(keep_indices)
        if removed == 0:
            return 0

        self._chunks = [self._chunks[i] for i in keep_indices]
        self._tokenized_corpus = [self._tokenized_corpus[i] for i in keep_indices]
        self._rebuild_bm25_and_meta_index()
        return removed

    def count(self) -> int:
        """Return total number of indexed chunks."""
        return len(self._chunks)

    def _get_allowed_indices(self, filter_dict: Optional[Dict[str, Any]]) -> Optional[np.ndarray]:
        """Compute sorted NumPy array of corpus indices satisfying filter_dict."""
        if not filter_dict:
            return None

        active_filters = {
            k: v for k, v in filter_dict.items()
            if v is not None and str(v).strip() != ""
        }
        if not active_filters:
            return None

        candidate_set: Optional[Set[int]] = None
        for field, val in active_filters.items():
            if field in self._meta_index:
                matched = self._meta_index[field].get(val, set())
            else:
                matched = {
                    i for i, c in enumerate(self._chunks)
                    if c["metadata"].get(field) == val
                }
            candidate_set = matched if candidate_set is None else (candidate_set & matched)
            if not candidate_set:
                return np.array([], dtype=np.int64)

        return np.array(sorted(candidate_set), dtype=np.int64) if candidate_set is not None else None

    def search(
        self,
        query: str,
        top_k: int = 10,
        filter_dict: Optional[Dict[str, Any]] = None,
        min_score: float = 0.0,
    ) -> List[BM25SearchResult]:
        """
        Retrieve top-k chunks matching the keyword query using BM25Okapi.
        Uses vectorized NumPy argpartition for <20ms latency on 10,000+ chunks.
        """
        if self._bm25 is None or not self._chunks or top_k <= 0:
            return []

        query_tokens = tokenize_technical_text(query)
        if not query_tokens:
            return []

        scores = np.asarray(self._bm25.get_scores(query_tokens), dtype=np.float64)
        allowed_idx = self._get_allowed_indices(filter_dict)

        if allowed_idx is not None:
            if len(allowed_idx) == 0:
                return []
            sub_scores = scores[allowed_idx]
            valid_mask = sub_scores > min_score
            if not np.any(valid_mask):
                return []
            filtered_indices = allowed_idx[valid_mask]
            filtered_scores = sub_scores[valid_mask]
        else:
            valid_mask = scores > min_score
            if not np.any(valid_mask):
                return []
            filtered_indices = np.nonzero(valid_mask)[0]
            filtered_scores = scores[filtered_indices]

        k = min(top_k, len(filtered_scores))
        if k == len(filtered_scores):
            order = np.argsort(-filtered_scores, kind="stable")
        else:
            top_part = np.argpartition(filtered_scores, -k)[-k:]
            order = top_part[np.argsort(-filtered_scores[top_part], kind="stable")]

        results: List[BM25SearchResult] = []
        for rank_idx, pos in enumerate(order, start=1):
            corpus_idx = int(filtered_indices[pos])
            item = self._chunks[corpus_idx]
            results.append(
                BM25SearchResult(
                    chunk_id=item["chunk_id"],
                    text=item["text"],
                    score=round(float(filtered_scores[pos]), 6),
                    rank=rank_idx,
                    metadata=dict(item["metadata"]),
                )
            )
        return results
