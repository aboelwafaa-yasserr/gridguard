"""
GridGuard AI - Citation Formatter & Final RAG Integration Test Suite (Sprint 3)
Student 4: AI Engineer 2 (RAG Assistant & Anomaly Detection)
Lane 2: AI Service (RAG & Stream)

Two layers:

1. Citation Formatter unit tests (`[Manual Name, Page X]`):
   - ABB manual, Siemens manual.
   - Multiple sources in a single answer.
   - Missing metadata handled safely (no fabricated source).
   - Invalid page numbers rejected.
   - A citation can never be borrowed from an unrelated chunk.

2. End-to-end integration over the *real* ABB + Siemens PDFs with the production
   ONNX `all-MiniLM-L6-v2` embedder:
   PDF Parser -> Chunker -> Vector Store -> Dense + BM25 -> RRF -> Citation Formatter.
   Every retrieved result must trace back to a real PDF file and a correct page,
   and the query/document embeddings must come from the same model (no index mixing).

`MockEmbedder` is intentionally NOT used here: these are genuine retrieval-quality
and provenance integration tests, so they run against the real local ONNX model.
The RRF algorithm and the production ONNX configuration are not modified.
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

import pytest

_AI_SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(_AI_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(_AI_SERVICE_DIR))

from src.embeddings.embedder import OnnxMiniLMEmbedder
from src.rag.chunker import RecursiveManualChunker
from src.rag.citation_formatter import (
    CitationFormatter,
    ProvenanceValidationError,
    validate_provenance,
)
from src.rag.hybrid_search import HybridRetriever
from src.rag.parser import PDFManualParser
from src.schemas.document import Citation
from src.vector_store import EmbeddingModelMismatchError, VectorStoreManager


ABB_MANUAL_PATH = _AI_SERVICE_DIR / "data" / "manuals" / "ABB" / "ABB_DIST_TRAFO_01_distribution-transformer-installation-manual.pdf"
SIEMENS_MANUAL_PATH = _AI_SERVICE_DIR / "data" / "manuals" / "Siemens" / "861-96019-en-07-11-17.pdf"

ABB_MANUAL_ID = "ABB_DIST_TRAFO_01"
ABB_TITLE = "ABB Distribution Transformer Manual"
SIEMENS_MANUAL_ID = "SIEMENS_8DA10_GIS_01"
SIEMENS_TITLE = "Siemens 8DA10 GIS Manual"

ONNX_MODEL_ID = "all-MiniLM-L6-v2"
ONNX_DIMENSION = 384


# ==============================================================================
# Fixtures
# ==============================================================================

def _onnx_embedder_available() -> bool:
    try:
        OnnxMiniLMEmbedder()
        return True
    except Exception:  # noqa: BLE001 - optional offline model; skip if unavailable
        return False


@pytest.fixture(scope="module")
def indexed_real_manuals():
    """
    Parse, chunk and index the real ABB + Siemens manuals once for the whole module
    with the production ONNX embedder, then yield the retriever plus the parsed
    manuals (for page-level traceability assertions).
    """
    if not (ABB_MANUAL_PATH.exists() and SIEMENS_MANUAL_PATH.exists()):
        pytest.skip("Real ABB/Siemens manuals are not present in data/manuals.")
    if not _onnx_embedder_available():
        pytest.skip("Offline ONNX all-MiniLM-L6-v2 embedder is unavailable.")

    tmp_dir = tempfile.mkdtemp(prefix="gg_citation_integration_")
    try:
        store = VectorStoreManager(
            persist_directory=tmp_dir,
            collection_name="citation_integration",
            embedder=OnnxMiniLMEmbedder(),
        )
        retriever = HybridRetriever(vector_store=store, rrf_k=60)
        parser = PDFManualParser()
        chunker = RecursiveManualChunker()

        pm_abb = parser.parse_file(
            ABB_MANUAL_PATH,
            manual_id=ABB_MANUAL_ID,
            manual_title=ABB_TITLE,
            manufacturer="ABB",
            asset_type="transformer",
        )
        retriever.index_manual(pm_abb, chunker=chunker)

        pm_siemens = parser.parse_file(
            SIEMENS_MANUAL_PATH,
            manual_id=SIEMENS_MANUAL_ID,
            manual_title=SIEMENS_TITLE,
            manufacturer="Siemens",
            asset_type="switchgear",
        )
        retriever.index_manual(pm_siemens, chunker=chunker)

        yield {
            "retriever": retriever,
            "tmp_dir": tmp_dir,
            "manuals": {ABB_MANUAL_ID: pm_abb, SIEMENS_MANUAL_ID: pm_siemens},
            "files": {ABB_MANUAL_ID: ABB_MANUAL_PATH.name, SIEMENS_MANUAL_ID: SIEMENS_MANUAL_PATH.name},
            "titles": {ABB_MANUAL_ID: ABB_TITLE, SIEMENS_MANUAL_ID: SIEMENS_TITLE},
        }
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _abb_meta(page_num: int = 15) -> dict:
    return {
        "manual_id": ABB_MANUAL_ID,
        "filename": ABB_MANUAL_PATH.name,
        "document_name": ABB_MANUAL_PATH.name,
        "manual_title": ABB_TITLE,
        "page_num": page_num,
        "manufacturer": "ABB",
        "asset_type": "transformer",
    }


def _siemens_meta(page_num: int = 200) -> dict:
    return {
        "manual_id": SIEMENS_MANUAL_ID,
        "filename": SIEMENS_MANUAL_PATH.name,
        "document_name": SIEMENS_MANUAL_PATH.name,
        "manual_title": SIEMENS_TITLE,
        "page_num": page_num,
        "manufacturer": "Siemens",
        "asset_type": "switchgear",
    }


# ==============================================================================
# 1. Citation Formatter - inline citation format
# ==============================================================================

def test_inline_citation_abb_manual():
    """ABB provenance renders exactly `[ABB Distribution Transformer Manual, Page 15]`."""
    assert (
        CitationFormatter.format_inline_citation(_abb_meta(15))
        == "[ABB Distribution Transformer Manual, Page 15]"
    )


def test_inline_citation_siemens_manual():
    """Siemens provenance renders exactly `[Siemens 8DA10 GIS Manual, Page 200]`."""
    assert (
        CitationFormatter.format_inline_citation(_siemens_meta(200))
        == "[Siemens 8DA10 GIS Manual, Page 200]"
    )


def test_inline_citation_uses_filename_when_requested():
    """`use_filename=True` swaps the display name for the source filename."""
    tag = CitationFormatter.format_inline_citation(_abb_meta(15), use_filename=True)
    assert tag == f"[{ABB_MANUAL_PATH.name}, Page 15]"


def test_inline_citation_falls_back_to_filename_when_title_absent():
    """Without a manual_title the formatter must fall back to the filename (never invent one)."""
    meta = _abb_meta(9)
    meta.pop("manual_title")
    assert CitationFormatter.format_inline_citation(meta) == f"[{ABB_MANUAL_PATH.name}, Page 9]"


# ==============================================================================
# 2. Citation Formatter - multiple sources & score retention
# ==============================================================================

def test_format_context_with_multiple_sources_and_deduplication():
    """A multi-source answer lists every distinct source exactly once and keeps both manuals."""
    results = [
        {"text": "Buchholz relay gas accumulation trip.", "rrf_score": 0.032,
         "dense_score": 0.88, "bm25_score": 12.1, "metadata": _abb_meta(15)},
        {"text": "SF6 density monitor WEGA indications.", "rrf_score": 0.031,
         "dense_score": 0.85, "bm25_score": 9.4, "metadata": _siemens_meta(200)},
        {"text": "Buchholz relay gas accumulation trip (repeat page).", "rrf_score": 0.030,
         "dense_score": 0.80, "bm25_score": 7.0, "metadata": _abb_meta(15)},
    ]

    ctx = CitationFormatter.format_context(results)

    assert "[ABB Distribution Transformer Manual, Page 15]" in ctx
    assert "[Siemens 8DA10 GIS Manual, Page 200]" in ctx
    assert "Verified Sources:" in ctx
    # Exactly two distinct sources despite three chunks (the ABB page repeats).
    bibliography = ctx.split("Verified Sources:")[1].strip().splitlines()
    assert len(bibliography) == 2


def test_format_chunk_preserves_text_and_scores():
    """format_chunk keeps the original excerpt text plus the dense/bm25/rrf scores."""
    item = {
        "text": "Conduct oil BDV dielectric strength verification >= 50 kV.",
        "rrf_score": 0.032,
        "dense_score": 0.8912,
        "bm25_score": 11.2345,
        "metadata": _abb_meta(27),
    }
    block = CitationFormatter.format_chunk(item, rank_index=1, include_scores=True)

    assert "Conduct oil BDV dielectric strength verification >= 50 kV." in block
    assert "dense=0.8912" in block
    assert "bm25=11.2345" in block
    assert "rrf=0.0320" in block
    assert "manual_id=ABB_DIST_TRAFO_01" in block
    assert "file=" + ABB_MANUAL_PATH.name in block


# ==============================================================================
# 3. Citation Formatter - safe handling of missing / invalid metadata
# ==============================================================================

def test_missing_metadata_raises_and_never_fabricates_source():
    """Incomplete provenance must raise, not emit a guessed citation."""
    for bad in (
        {"filename": "x.pdf", "page_num": 1},                       # no manual_id
        {"manual_id": ABB_MANUAL_ID, "page_num": 1},                # no filename/document_name
        {"manual_id": ABB_MANUAL_ID, "filename": "", "page_num": 1},  # blank filename
        {"manual_id": "", "filename": "x.pdf", "page_num": 1},        # blank manual_id
    ):
        with pytest.raises(ProvenanceValidationError):
            validate_provenance(bad)
        with pytest.raises(ProvenanceValidationError):
            CitationFormatter.format_inline_citation(bad)


def test_invalid_page_number_is_rejected():
    """Non-positive, non-integer and missing page numbers are rejected."""
    for bad_page in (0, -3, "N/A", None, 3.5):
        meta = _abb_meta(15)
        meta["page_num"] = bad_page
        with pytest.raises(ProvenanceValidationError):
            validate_provenance(meta)
        with pytest.raises(ProvenanceValidationError):
            CitationFormatter.format_inline_citation(meta)


def test_format_context_refuses_chunk_without_provenance():
    """
    A single unverifiable chunk must make formatting fail loudly rather than
    silently dropping it or emitting an unattributed excerpt.
    """
    results = [
        {"text": "verified excerpt", "metadata": _abb_meta(15)},
        {"text": "orphan excerpt has no provenance", "metadata": {"page_num": 3}},
    ]
    with pytest.raises(ProvenanceValidationError):
        CitationFormatter.format_context(results)


# ==============================================================================
# 4. Citation Formatter - citation is bound to its own chunk
# ==============================================================================

def test_citation_never_borrows_another_chunks_source():
    """
    Each citation is derived strictly from its own chunk's metadata: an ABB chunk
    can never cite the Siemens manual and vice versa.
    """
    abb_tag = CitationFormatter.format_inline_citation(_abb_meta(15))
    siemens_tag = CitationFormatter.format_inline_citation(_siemens_meta(200))

    assert siemens_tag not in abb_tag
    assert abb_tag not in siemens_tag

    abb_block = CitationFormatter.format_chunk(
        {"text": "abb text", "metadata": _abb_meta(15)}, rank_index=1
    )
    siemens_block = CitationFormatter.format_chunk(
        {"text": "siemens text", "metadata": _siemens_meta(200)}, rank_index=1
    )
    assert siemens_tag not in abb_block
    assert abb_tag not in siemens_block


def test_to_citations_maps_provenance_to_pydantic_schema():
    """to_citations maps each result's own provenance into a Citation object."""
    results = [
        {"text": "abb excerpt", "dense_score": 0.9, "metadata": _abb_meta(15)},
        {"text": "siemens excerpt", "rrf_score": 0.02, "metadata": _siemens_meta(200)},
    ]
    citations = CitationFormatter.to_citations(results)

    assert len(citations) == 2
    assert all(isinstance(c, Citation) for c in citations)

    assert citations[0].manual_id == ABB_MANUAL_ID
    assert citations[0].document_name == ABB_MANUAL_PATH.name
    assert citations[0].page_num == 15
    assert citations[0].excerpt == "abb excerpt"

    assert citations[1].manual_id == SIEMENS_MANUAL_ID
    assert citations[1].document_name == SIEMENS_MANUAL_PATH.name
    assert citations[1].page_num == 200
    for c in citations:
        assert 0.0 <= c.similarity_score <= 1.0


# ==============================================================================
# 5. End-to-end integration (ONNX): PDF -> Chunker -> Vector Store -> Dense+BM25 -> RRF -> Formatter
# ==============================================================================

def test_end_to_end_pdf_to_citation_abb_and_siemens(indexed_real_manuals):
    """A real ABB query and a real Siemens query each produce a correct, verifiable citation."""
    retriever = indexed_real_manuals["retriever"]
    files = indexed_real_manuals["files"]
    titles = indexed_real_manuals["titles"]

    cases = [
        ("buchholz relay connected between the transformer tank and the conservator", ABB_MANUAL_ID, "buchholz"),
        ("density monitor indications and control elements WEGA", SIEMENS_MANUAL_ID, "wega"),
    ]

    print("\nEnd-to-end citations (ONNX all-MiniLM-L6-v2):")
    for query, manual_id, keyword in cases:
        resp = retriever.search(query, top_k=3)
        assert resp.results, f"no results for {query!r}"

        top = resp.results[0]
        assert top.metadata["manual_id"] == manual_id
        assert keyword in top.text.lower()
        assert top.rrf_score > 0.0
        assert top.text.strip()

        expected_page = top.metadata["page_num"]
        assert top.citation == f"[{titles[manual_id]}, Page {expected_page}]"
        assert top.citation in resp.formatted_context
        assert resp.citations[0].manual_id == manual_id
        assert resp.citations[0].page_num == expected_page
        print(f"    {query[:56]!r} -> {top.citation}")


def test_search_results_preserve_original_text_scores_order_and_source(indexed_real_manuals):
    """search() must retain original text, all scores, descending order and provenance metadata."""
    retriever = indexed_real_manuals["retriever"]

    resp = retriever.search("8DA10 SF6 gas density monitor pressure", top_k=5)
    assert 1 <= len(resp.results) <= 5

    scores = [r.rrf_score for r in resp.results]
    assert scores == sorted(scores, reverse=True), "results are not ranked by descending RRF score"

    for r in resp.results:
        # Original stored text is preserved verbatim.
        stored = retriever.vector_store.collection.get(ids=[r.chunk_id], include=["documents"])
        assert stored["documents"][0] == r.text
        # Provenance metadata is retained on the result object.
        assert r.metadata["manual_id"] and r.metadata["filename"] and r.metadata["page_num"]
        # Every result carries a formatted citation and appears in the formatted context.
        assert r.citation.startswith("[") and r.citation.endswith("]")
        assert r.citation in resp.formatted_context

    assert len(resp.citations) == len(resp.results)


def test_every_result_traces_to_real_pdf_and_correct_page(indexed_real_manuals):
    """
    For every retrieved result across several queries:
      - manual_id is one of the indexed manuals;
      - filename equals that manual's real PDF filename;
      - page_num is within range and exists as a real parsed page;
      - the chunk's text genuinely comes from that page's text/tables;
      - the citation references exactly the result's own manual and page.
    """
    retriever = indexed_real_manuals["retriever"]
    manuals = indexed_real_manuals["manuals"]
    files = indexed_real_manuals["files"]
    titles = indexed_real_manuals["titles"]

    def page_corpus(manual_id: str, page_num: int) -> str:
        pm = manuals[manual_id]
        page = next((p for p in pm.pages if p.page_num == page_num), None)
        assert page is not None, f"{manual_id} has no page {page_num}"
        tables = "\n".join(t.to_markdown() for t in page.tables)
        return f"{page.text}\n{tables}"

    queries = [
        "buchholz relay gas accumulation trip isolating the transformer",
        "transformer oil filling filtering device bottom of the tank",
        "SF6 gas compartments distribution working on switchgear",
        "manometer pressure gauge SF6 gas compartments",
    ]

    checked = 0
    for query in queries:
        resp = retriever.search(query, top_k=5)
        for r in resp.results:
            manual_id = r.metadata["manual_id"]
            page_num = int(r.metadata["page_num"])
            assert manual_id in manuals, f"unexpected manual_id {manual_id}"
            pm = manuals[manual_id]

            # filename matches the real PDF; page within the manual's real range.
            assert r.metadata["filename"] == files[manual_id]
            assert 1 <= page_num <= pm.total_pages

            # chunk_id encodes the same manual + page (deterministic provenance link).
            assert r.chunk_id.startswith(f"{manual_id}_p{page_num}_")

            # The chunk text genuinely originates from that page's text/tables.
            corpus = page_corpus(manual_id, page_num)
            chunk_tokens = set(re.findall(r"\w+", r.text.lower()))
            corpus_tokens = set(re.findall(r"\w+", corpus.lower()))
            overlap = len(chunk_tokens & corpus_tokens) / max(1, len(chunk_tokens))
            assert overlap >= 0.6, (
                f"chunk {r.chunk_id} only {overlap:.0%} matches {manual_id} page {page_num}"
            )

            # The citation is bound to this result's own manual + page.
            assert r.citation == f"[{titles[manual_id]}, Page {page_num}]"
            checked += 1

    assert checked > 0, "no results were checked"


def test_query_and_document_embeddings_come_from_same_model(indexed_real_manuals):
    """
    Requirement: with ONNX selected, document embeddings and query embeddings must
    come from the same model, and the persisted collection must record that identity.
    """
    retriever = indexed_real_manuals["retriever"]
    embedder = retriever.vector_store.embedder

    assert embedder.model_id == ONNX_MODEL_ID
    assert embedder.dimension == ONNX_DIMENSION

    doc_vec = embedder.embed_documents(["SF6 gas density monitor"])[0]
    query_vec = embedder.embed_query("SF6 gas density monitor")
    assert len(doc_vec) == ONNX_DIMENSION
    assert len(query_vec) == ONNX_DIMENSION

    meta = retriever.vector_store.collection.metadata
    assert meta.get("embedding_model") == ONNX_MODEL_ID
    assert int(meta.get("embedding_dimension")) == ONNX_DIMENSION

    # Every stored vector is 384-dim: no mixed-dimension index.
    stored = retriever.vector_store.collection.get(include=["embeddings"])
    embeddings = stored.get("embeddings")
    assert embeddings is not None and len(embeddings) > 0
    assert all(len(v) == ONNX_DIMENSION for v in embeddings)


def test_real_index_rejects_different_embedding_model(indexed_real_manuals):
    """Opening the real ONNX index with a different model/dimension must be refused."""
    tmp_dir = indexed_real_manuals["tmp_dir"]

    class _OtherModelEmbedder(OnnxMiniLMEmbedder):
        model_id = "some-other-model"
        dimension = 768

    with pytest.raises(EmbeddingModelMismatchError):
        VectorStoreManager(
            persist_directory=tmp_dir,
            collection_name="citation_integration",
            embedder=_OtherModelEmbedder(),
        )
