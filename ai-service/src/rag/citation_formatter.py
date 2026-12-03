"""
GridGuard AI - Verified Document Provenance & Citation Formatter (Sprint 3)
Student 4: AI Engineer 2 (RAG Assistant & Anomaly Detection)
Lane 2: AI Service (RAG & Stream)

Validates strict provenance metadata (manual_id, filename, page_num) and formats
retrieved technical context with exact `[Manual Name, Page X]` citations.
"""

from typing import Any, Dict, List, Optional, Sequence
from pydantic import BaseModel

from ..schemas.document import Citation


class ProvenanceValidationError(ValueError):
    """Raised when retrieved metadata violates mandatory provenance constraints."""


def validate_provenance(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate that a chunk's metadata retains verified manual_id, filename, and page_num.
    """
    if not isinstance(metadata, dict):
        raise ProvenanceValidationError("Metadata must be a dictionary.")

    manual_id = str(metadata.get("manual_id") or "").strip()
    if not manual_id:
        raise ProvenanceValidationError("Missing verified 'manual_id' in chunk metadata.")

    filename = str(metadata.get("filename") or metadata.get("document_name") or "").strip()
    if not filename:
        raise ProvenanceValidationError("Missing verified 'filename' (or 'document_name') in chunk metadata.")

    raw_page = metadata.get("page_num")
    # Reject non-integral page numbers instead of silently truncating them (3.5 -> 3),
    # which would emit a citation pointing at the wrong physical page.
    if isinstance(raw_page, float) and not raw_page.is_integer():
        raise ProvenanceValidationError(f"Invalid 'page_num' value: {raw_page!r}")
    try:
        page_num = int(raw_page)
    except (TypeError, ValueError) as exc:
        raise ProvenanceValidationError(f"Invalid 'page_num' value: {raw_page!r}") from exc

    if page_num < 1:
        raise ProvenanceValidationError(f"'page_num' must be >= 1, got {page_num}.")

    manual_name = str(metadata.get("manual_title") or filename).strip() or filename

    return {
        "manual_id": manual_id,
        "filename": filename,
        "manual_name": manual_name,
        "page_num": page_num,
        "manufacturer": str(metadata.get("manufacturer") or "Unknown"),
        "asset_type": str(metadata.get("asset_type") or "electrical_equipment"),
    }


def _extract_fields(item: Any) -> Dict[str, Any]:
    """Extract normalized text, metadata, and scores from dict or Pydantic result objects."""
    if isinstance(item, dict):
        meta = dict(item.get("metadata") or {})
        text = str(item.get("text") or item.get("chunk_text") or item.get("excerpt") or "").strip()
        rrf_score = item.get("rrf_score")
        dense_score = item.get("dense_score")
        bm25_score = item.get("bm25_score")
    elif isinstance(item, BaseModel):
        data = item.model_dump()
        meta = dict(data.get("metadata") or {})
        text = str(data.get("text") or data.get("chunk_text") or data.get("excerpt") or "").strip()
        rrf_score = data.get("rrf_score")
        dense_score = data.get("dense_score")
        bm25_score = data.get("bm25_score")
    else:
        raise TypeError(f"Unsupported result type for citation formatting: {type(item)}")

    prov = validate_provenance(meta)
    return {
        "text": text,
        "meta": meta,
        "prov": prov,
        "rrf_score": rrf_score,
        "dense_score": dense_score,
        "bm25_score": bm25_score,
    }


class CitationFormatter:
    """
    Formats hybrid search chunks into grounded LLM context blocks and verified
    provenance strings strictly matching: `[Manual Name, Page X]`.
    """

    @staticmethod
    def format_inline_citation(
        metadata_or_item: Any,
        use_filename: bool = False,
    ) -> str:
        """
        Return verified provenance tag strictly in format `[Manual Name, Page X]`.
        """
        meta = (
            metadata_or_item.get("metadata", metadata_or_item)
            if isinstance(metadata_or_item, dict)
            else getattr(metadata_or_item, "metadata", {})
        )
        prov = validate_provenance(meta)
        display_name = prov["filename"] if use_filename else prov["manual_name"]
        return f"[{display_name}, Page {prov['page_num']}]"

    @classmethod
    def format_chunk(
        cls,
        item: Any,
        rank_index: Optional[int] = None,
        include_scores: bool = True,
        use_filename: bool = False,
    ) -> str:
        """Format a single retrieved chunk with verified provenance header."""
        extracted = _extract_fields(item)
        prov = extracted["prov"]
        citation_tag = cls.format_inline_citation(extracted["meta"], use_filename=use_filename)

        prefix = f"Excerpt {rank_index} " if rank_index is not None else ""
        details = [f"manual_id={prov['manual_id']}", f"file={prov['filename']}"]

        if include_scores:
            if extracted["rrf_score"] is not None:
                details.append(f"rrf={float(extracted['rrf_score']):.4f}")
            if extracted["dense_score"] is not None:
                details.append(f"dense={float(extracted['dense_score']):.4f}")
            if extracted["bm25_score"] is not None:
                details.append(f"bm25={float(extracted['bm25_score']):.4f}")

        header = f"{prefix}{citation_tag} ({', '.join(details)})"
        return f"{header}\n{extracted['text']}"

    @classmethod
    def format_context(
        cls,
        results: Sequence[Any],
        include_scores: bool = True,
        use_filename: bool = False,
        max_chunks: Optional[int] = None,
    ) -> str:
        """
        Format top-k retrieved chunks into grounded LLM prompt context and append
        a deduplicated bibliography of verified `[Manual Name, Page X]` citations.
        """
        if not results:
            return "No verified technical documentation excerpts found."

        selected = list(results[:max_chunks]) if max_chunks else list(results)
        blocks: List[str] = []
        unique_citations: List[str] = []
        seen = set()

        for idx, item in enumerate(selected, start=1):
            blocks.append(
                cls.format_chunk(
                    item=item,
                    rank_index=idx,
                    include_scores=include_scores,
                    use_filename=use_filename,
                )
            )
            cit = cls.format_inline_citation(item, use_filename=use_filename)
            if cit not in seen:
                seen.add(cit)
                unique_citations.append(cit)

        context_body = "\n\n---\n\n".join(blocks)
        references_block = "Verified Sources:\n" + "\n".join(f"- {c}" for c in unique_citations)
        return f"{context_body}\n\n{references_block}"

    @staticmethod
    def to_citations(results: Sequence[Any]) -> List[Citation]:
        """Convert hybrid search results into Pydantic Document Citation objects."""
        citations: List[Citation] = []
        for item in results:
            extracted = _extract_fields(item)
            prov = extracted["prov"]
            score = extracted["dense_score"]
            if score is None:
                score = min(1.0, float(extracted["rrf_score"] or 0.0) * 30.0)
            citations.append(
                Citation(
                    document_name=prov["filename"],
                    manual_id=prov["manual_id"],
                    manufacturer=prov["manufacturer"],
                    asset_type=prov["asset_type"],
                    page_num=prov["page_num"],
                    similarity_score=round(max(0.0, min(1.0, float(score))), 4),
                    excerpt=extracted["text"],
                    images=[],
                )
            )
        return citations
