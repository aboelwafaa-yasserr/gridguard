"""
GridGuard AI - Hybrid Retrieval Accuracy Evaluation (Sprint 3)
Student 4: AI Engineer 2 (RAG Assistant & Anomaly Detection)
Lane 2: AI Service (RAG & Stream)

End-to-end Retrieval Accuracy tests against the *real* shipped OEM manuals
(ABB distribution-transformer manual, Siemens 8DA10 GIS manual).

Unlike the structural unit tests, these tests assert **page-precise ground truth**:
each known engineering question must retrieve a chunk whose `manual_id`, `page_num`,
and textual evidence match the *canonical page* that actually documents the answer.
Returning "3 results" is explicitly *not* sufficient.

The reference set contains 19 engineering questions covering the required topics
(Buchholz Relay, Transformer Temperature, Oil Level, SF6 Gas Pressure, Density
Monitor, Fault Codes, Equipment Model Numbers) and reports the standard retrieval
metrics (Recall@3, Precision@3, MRR, Top-1, Hit@3).

Embedding note
--------------
Production retrieval is indexed with the configured provider (see
EMBEDDING_PROVIDER / get_embedder(); the recommended production default is the
local offline ONNX `all-MiniLM-L6-v2`, with Gemini `models/gemini-embedding-001`
kept as a switchable alternative). To keep this accuracy suite deterministic,
offline and quota-free it indexes the real PDFs with the same local ONNX
`all-MiniLM-L6-v2` embedder used in production. The assertions therefore measure
genuine semantic retrieval quality, not hash/placeholder noise.

Ground truth = the canonical page(s) whose text documents the answer, plus an
evidence keyword that must appear in the chunk (extracted by scanning the PDFs;
see gg_compare / the page-level scans). The shipped OEM manuals contain no real
fault-code tables, so fault-code behaviour is exercised with a fault-code-style
query mapped to the Buchholz page that truly documents the trip mechanism
(exact fault-code token matching itself is covered by the BM25 unit tests).
"""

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
from src.rag.hybrid_search import HybridRetriever
from src.rag.parser import PDFManualParser
from src.vector_store import EmbeddingModelMismatchError, VectorStoreManager


ABB_MANUAL_PATH = _AI_SERVICE_DIR / "data" / "manuals" / "ABB" / "ABB_DIST_TRAFO_01_distribution-transformer-installation-manual.pdf"
SIEMENS_MANUAL_PATH = _AI_SERVICE_DIR / "data" / "manuals" / "Siemens" / "861-96019-en-07-11-17.pdf"

ABB_MANUAL_ID = "ABB_DIST_TRAFO_01"
SIEMENS_MANUAL_ID = "SIEMENS_8DA10_GIS_01"

ABB_TOTAL_PAGES = 33
SIEMENS_TOTAL_PAGES = 214

# (question, expected manual_id, canonical ground-truth page(s); None = any page, evidence keyword)
RETRIEVAL_CASES = [
    # --- ABB distribution transformer manual ---
    ("buchholz relay connected between the transformer tank and the conservator",
     ABB_MANUAL_ID, {17}, "buchholz"),
    ("gas sampling from the buchholz relay using the petcock before energizing",
     ABB_MANUAL_ID, {18}, "pet"),
    ("buchholz relay inspection while in service for supplied transformers",
     ABB_MANUAL_ID, {28}, "buchholz"),
    ("fault code F-012 buchholz relay gas accumulation trip requires isolating the transformer",
     ABB_MANUAL_ID, {17}, "buchholz"),
    ("transformer temperature indicator capillary tubing and dial glasses",
     ABB_MANUAL_ID, {29}, "temperature"),
    ("transformer oil filling pumping oil into the bottom of the tank with a filtering device",
     ABB_MANUAL_ID, {12}, "oil"),
    ("conservator oil level gauge and its function",
     ABB_MANUAL_ID, {15}, "oil"),
    ("recommended maintenance schedule frequency of inspection table",
     ABB_MANUAL_ID, {30}, "maintenance"),
    # --- Siemens 8DA10 GIS switchgear manual ---
    ("insulating gas SF6 sealed pressure system greenhouse gas",
     SIEMENS_MANUAL_ID, {35}, "sf"),
    ("characteristics of gas pressure as a function of temperature",
     SIEMENS_MANUAL_ID, {36}, "gas"),
    ("checking the SF6 gas pressure to exclude gas losses during transportation",
     SIEMENS_MANUAL_ID, {60}, "sf"),
    ("filling the busbar run with SF6 gas and the filling pressure rating plate",
     SIEMENS_MANUAL_ID, {97}, "sf"),
    ("gas filling valve vacuum pump circuit breaker housings locking cap",
     SIEMENS_MANUAL_ID, {103}, "gas"),
    ("checking the SF6 gas filling and gas pressure before commissioning",
     SIEMENS_MANUAL_ID, {131}, "sf"),
    ("gas compartments distribution for working on switchgear during operation",
     SIEMENS_MANUAL_ID, {24}, "gas"),
    ("manometer pressure gauge reading for the SF6 gas compartments",
     SIEMENS_MANUAL_ID, {133}, "manometer"),
    ("density monitor indications and control elements WEGA",
     SIEMENS_MANUAL_ID, {200}, "wega"),
    ("8DA10 switchgear equipment model type name",
     SIEMENS_MANUAL_ID, None, "8da10"),
    ("maintenance of the fixed mounted circuit breaker switchgear 8DA10 under normal operation",
     SIEMENS_MANUAL_ID, {203}, "maintenance"),
]

# Required engineering topics -> the reference questions that cover each one.
TOPIC_COVERAGE = {
    "Buchholz Relay": [
        "buchholz relay connected between the transformer tank and the conservator",
        "gas sampling from the buchholz relay using the petcock before energizing",
        "buchholz relay inspection while in service for supplied transformers",
    ],
    "Transformer Temperature": [
        "transformer temperature indicator capillary tubing and dial glasses",
    ],
    "Oil Level": [
        "transformer oil filling pumping oil into the bottom of the tank with a filtering device",
        "conservator oil level gauge and its function",
    ],
    "SF6 Gas Pressure": [
        "insulating gas SF6 sealed pressure system greenhouse gas",
        "checking the SF6 gas pressure to exclude gas losses during transportation",
        "filling the busbar run with SF6 gas and the filling pressure rating plate",
    ],
    "Density Monitor": [
        "manometer pressure gauge reading for the SF6 gas compartments",
        "density monitor indications and control elements WEGA",
    ],
    "Fault Codes": [
        "fault code F-012 buchholz relay gas accumulation trip requires isolating the transformer",
        "maintenance of the fixed mounted circuit breaker switchgear 8DA10 under normal operation",
    ],
    "Equipment Model Numbers": [
        "8DA10 switchgear equipment model type name",
    ],
}


def _onnx_embedder_available() -> bool:
    try:
        OnnxMiniLMEmbedder()
        return True
    except Exception:  # noqa: BLE001 - optional offline model; skip if unavailable
        return False


@pytest.fixture(scope="module")
def indexed_real_manuals():
    """
    Parse, chunk and index the real ABB + Siemens manuals once for the whole module,
    then yield a ready HybridRetriever over a temporary ChromaDB collection.
    """
    if not (ABB_MANUAL_PATH.exists() and SIEMENS_MANUAL_PATH.exists()):
        pytest.skip("Real ABB/Siemens manuals are not present in data/manuals.")
    if not _onnx_embedder_available():
        pytest.skip("Offline ONNX all-MiniLM-L6-v2 embedder is unavailable.")

    tmp_dir = tempfile.mkdtemp(prefix="gg_retrieval_accuracy_")
    try:
        store = VectorStoreManager(
            persist_directory=tmp_dir,
            collection_name="retrieval_accuracy",
            embedder=OnnxMiniLMEmbedder(),
        )
        retriever = HybridRetriever(vector_store=store, rrf_k=60)

        parser = PDFManualParser()
        chunker = RecursiveManualChunker()

        pm_abb = parser.parse_file(
            ABB_MANUAL_PATH,
            manual_id=ABB_MANUAL_ID,
            manual_title="ABB Distribution Transformer Installation Manual",
            manufacturer="ABB",
            asset_type="transformer",
        )
        retriever.index_manual(pm_abb, chunker=chunker)

        pm_siemens = parser.parse_file(
            SIEMENS_MANUAL_PATH,
            manual_id=SIEMENS_MANUAL_ID,
            manual_title="Siemens 8DA10 GIS Switchgear Instruction Manual",
            manufacturer="Siemens",
            asset_type="switchgear",
        )
        retriever.index_manual(pm_siemens, chunker=chunker)

        yield retriever
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ==============================================================================
# Relevance helpers + metric computation (page-precise ground truth)
# ==============================================================================

def _is_relevant(result, manual_id, pages, keyword) -> bool:
    if result.metadata.get("manual_id") != manual_id:
        return False
    if pages is not None and result.metadata.get("page_num") not in pages:
        return False
    if keyword and keyword.lower() not in result.text.lower():
        return False
    return True


def _relevant_chunk_count(retriever, manual_id, pages, keyword) -> int:
    stored = retriever.vector_store.collection.get(include=["documents", "metadatas"])
    docs = stored.get("documents") or []
    metas = stored.get("metadatas") or []
    total = 0
    for i, meta in enumerate(metas):
        if meta.get("manual_id") != manual_id:
            continue
        if pages is not None and meta.get("page_num") not in pages:
            continue
        if keyword and keyword.lower() not in (docs[i] or "").lower():
            continue
        total += 1
    return total


def _evaluate(retriever) -> dict:
    """Compute Recall@3, Precision@3, MRR, Top-1 and Hit@3 over all RETRIEVAL_CASES."""
    n = len(RETRIEVAL_CASES)
    recall_sum = precision_sum = rr_sum = 0.0
    top1_hits = hit3 = 0
    per_case = []

    for question, manual_id, pages, keyword in RETRIEVAL_CASES:
        total_relevant = _relevant_chunk_count(retriever, manual_id, pages, keyword)
        top3 = retriever.search(question, top_k=3).results[:3]
        relevant = [r for r in top3 if _is_relevant(r, manual_id, pages, keyword)]

        precision3 = len(relevant) / 3.0
        recall3 = min(1.0, len(relevant) / total_relevant) if total_relevant else 0.0
        rr = next((1.0 / i for i, r in enumerate(top3, 1) if _is_relevant(r, manual_id, pages, keyword)), 0.0)
        top1 = bool(top3) and _is_relevant(top3[0], manual_id, pages, keyword)
        hit = bool(relevant)

        precision_sum += precision3
        recall_sum += recall3
        rr_sum += rr
        top1_hits += int(top1)
        hit3 += int(hit)
        per_case.append((question, total_relevant, len(relevant), top1))

    return {
        "n": n,
        "recall3": recall_sum / n,
        "precision3": precision_sum / n,
        "mrr": rr_sum / n,
        "top1": top1_hits / n,
        "hit3": hit3 / n,
        "per_case": per_case,
    }


# ==============================================================================
# 1. Test-set coverage and ground-truth validity
# ==============================================================================

def test_case_set_covers_required_topics_and_min_size():
    """The reference set must cover every required topic and hold at least 15 questions."""
    questions = {case[0] for case in RETRIEVAL_CASES}
    for topic, topic_questions in TOPIC_COVERAGE.items():
        for q in topic_questions:
            assert q in questions, f"topic '{topic}' question not in the reference set: {q}"
    assert len(RETRIEVAL_CASES) >= 15, "reference set must contain at least 15 questions"
    assert set(TOPIC_COVERAGE) == {
        "Buchholz Relay", "Transformer Temperature", "Oil Level", "SF6 Gas Pressure",
        "Density Monitor", "Fault Codes", "Equipment Model Numbers",
    }


def test_every_case_has_ground_truth_chunks(indexed_real_manuals):
    """Sanity check: every question must map to >=1 real, verifiable chunk in the index."""
    for question, manual_id, pages, keyword in RETRIEVAL_CASES:
        count = _relevant_chunk_count(indexed_real_manuals, manual_id, pages, keyword)
        assert count >= 1, f"ground truth for '{question}' matched no indexed chunk"


# ==============================================================================
# 2. Aggregate retrieval quality metrics
# ==============================================================================

def test_hybrid_retrieval_quality_metrics(indexed_real_manuals):
    """
    Recall@3 / Precision@3 / MRR / Top-1 / Hit@3 over the full reference set must
    stay above the measured regression floors for the production ONNX embedder.
    """
    m = _evaluate(indexed_real_manuals)
    print(
        f"\nRetrieval metrics ({m['n']} questions, ONNX all-MiniLM-L6-v2): "
        f"Recall@3={m['recall3']:.3f} Precision@3={m['precision3']:.3f} "
        f"MRR={m['mrr']:.3f} Top-1={m['top1']:.3f} Hit@3={m['hit3']:.3f}"
    )
    for question, total_relevant, hits, top1 in m["per_case"]:
        print(f"    [{'OK ' if top1 else 'MISS'}] R={total_relevant} rel@3={hits} | {question[:66]}")

    assert m["recall3"] >= 0.55
    assert m["precision3"] >= 0.22
    assert m["mrr"] >= 0.65
    assert m["top1"] >= 0.50
    assert m["hit3"] >= 0.80


def test_hybrid_retrieval_discriminates_across_manuals(indexed_real_manuals):
    """
    A query about one asset must be answered predominantly from the correct manual
    (no wholesale cross-manual confusion between ABB and Siemens).
    """
    correct = 0
    for question, manual_id, _pages, _keyword in RETRIEVAL_CASES:
        top = indexed_real_manuals.search(question, top_k=1).results
        if top and top[0].metadata["manual_id"] == manual_id:
            correct += 1
    rate = correct / len(RETRIEVAL_CASES)
    assert rate >= 0.75, f"top-1 manual discriminates only {rate:.2f} of the time"


def test_hybrid_retrieval_fuses_both_engines(indexed_real_manuals):
    """
    The top hit for a keyword-rich technical query must be supported by BOTH engines
    (dense + BM25), proving RRF is genuinely fusing rather than echoing one engine.
    """
    resp = indexed_real_manuals.search("Buchholz relay gas oil temperature", top_k=5)
    top = resp.results[0]

    assert top.dense_rank is not None, "dense engine returned no candidate for the top hit"
    assert top.bm25_rank is not None, "BM25 engine returned no candidate for the top hit"
    assert top.dense_score is not None and top.bm25_score is not None
    assert top.rrf_score > 0.0


# ==============================================================================
# 3. Embedding-model isolation (no mixing of indices with different dimensions)
# ==============================================================================

def test_vector_store_rejects_mismatched_embedding_model():
    """
    A collection built with one embedding model/dimension must refuse to open with a
    different one, so document and query embeddings can never come from mixed models.
    """
    class _OtherDimEmbedder(OnnxMiniLMEmbedder):
        model_id = "other-model"
        dimension = 768

    tmp_dir = tempfile.mkdtemp(prefix="gg_guard_")
    try:
        VectorStoreManager(
            persist_directory=tmp_dir,
            collection_name="guard_col",
            embedder=OnnxMiniLMEmbedder(),
        )
        with pytest.raises(EmbeddingModelMismatchError):
            VectorStoreManager(
                persist_directory=tmp_dir,
                collection_name="guard_col",
                embedder=_OtherDimEmbedder(),
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


# ==============================================================================
# 4. Provenance of every chunk over the real index
# ==============================================================================

def test_every_indexed_chunk_has_valid_provenance(indexed_real_manuals):
    """
    Every persisted chunk must carry a valid manual_id, filename and in-range page_num
    matching the real manual it came from.
    """
    from src.rag.citation_formatter import validate_provenance

    stored = indexed_real_manuals.vector_store.collection.get(include=["metadatas"])
    metas = stored.get("metadatas") or []
    assert len(metas) > 0

    page_limits = {ABB_MANUAL_ID: ABB_TOTAL_PAGES, SIEMENS_MANUAL_ID: SIEMENS_TOTAL_PAGES}
    expected_files = {
        ABB_MANUAL_ID: ABB_MANUAL_PATH.name,
        SIEMENS_MANUAL_ID: SIEMENS_MANUAL_PATH.name,
    }

    for meta in metas:
        validate_provenance(meta)  # raises ProvenanceValidationError if incomplete
        manual_id = meta["manual_id"]
        assert manual_id in page_limits, f"unexpected manual_id {manual_id}"
        assert 1 <= int(meta["page_num"]) <= page_limits[manual_id], (
            f"page_num {meta['page_num']} out of range for {manual_id}"
        )
        assert meta["filename"] == expected_files[manual_id], (
            f"filename {meta['filename']} does not match {expected_files[manual_id]}"
        )
