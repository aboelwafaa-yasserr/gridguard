"""
GridGuard AI - Sprint 3 Hybrid Retrieval & Citation Provenance Test Suite
Student 4: AI Engineer 2 (RAG Assistant & Anomaly Detection)
Lane 2: AI Service (RAG & Stream)

Verifies:
1. PyMuPDF PDFManualParser (text, Markdown tables, fault codes, model numbers, provenance).
2. RecursiveManualChunker (500 tokens / 50 token overlap, strict metadata enforcement).
3. BM25Okapi keyword index (exact electrical fault codes & OEM model number retrieval).
4. HybridRetriever with Reciprocal Rank Fusion (ChromaDB dense + BM25 sparse).
5. CitationFormatter (`[Manual Name, Page X]` provenance validation & formatting).
6. Hybrid search latency SLA (< 200ms across 10,000 indexed chunks).
7. Real ABB & Siemens technical PDF manuals end-to-end verification.
"""

import io
import shutil
import sys
import tempfile
import time
from pathlib import Path
import pymupdf
import pytest

_AI_SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(_AI_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(_AI_SERVICE_DIR))

from src.embeddings.embedder import MockEmbedder
from src.rag.bm25_retriever import BM25Retriever, tokenize_technical_text
from src.rag.chunker import ManualChunk, RecursiveManualChunker, count_tokens
from src.rag.citation_formatter import (
    CitationFormatter,
    ProvenanceValidationError,
    validate_provenance,
)
from src.rag.hybrid_search import HybridRetriever
from src.rag.parser import PDFManualParser
from src.vector_store import VectorStoreManager


ABB_MANUAL_PATH = _AI_SERVICE_DIR / "data" / "manuals" / "ABB" / "ABB_DIST_TRAFO_01_distribution-transformer-installation-manual.pdf"
SIEMENS_MANUAL_PATH = _AI_SERVICE_DIR / "data" / "manuals" / "Siemens" / "861-96019-en-07-11-17.pdf"


@pytest.fixture
def temp_chroma_dir():
    temp_dir = tempfile.mkdtemp(prefix="hybrid_rag_test_")
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def hybrid_retriever(temp_chroma_dir):
    store = VectorStoreManager(
        persist_directory=temp_chroma_dir,
        collection_name="test_hybrid_manuals",
        embedder=MockEmbedder(dimension=128),
    )
    return HybridRetriever(vector_store=store, rrf_k=60)


def _build_pdf_bytes_with_table() -> bytes:
    """Create a 2-page ABB/Schneider technical PDF containing text + bordered fault table."""
    doc = pymupdf.open()

    p1 = doc.new_page()
    p1.insert_text(
        (50, 60),
        "1. ABB Distribution Transformer Fault Codes & Diagnostics\n"
        "Model: TrafoStar 220kV ONAN/ONAF.\n"
        "Fault Code F-012 indicates Buchholz relay upper float gas accumulation exceeding 250 cm3.\n"
        "Immediate trip action is required when dissolved gas analysis (DGA) reveals acetylene.",
    )

    p2 = doc.new_page()
    p2.insert_text(
        (50, 50),
        "2. Fault Code Reference Table",
    )
    # Draw bordered table so PyMuPDF find_tables() detects it reliably
    x_cols = [50, 140, 320, 540]
    y_rows = [80, 110, 140, 170]
    for y in y_rows:
        p2.draw_line((x_cols[0], y), (x_cols[-1], y))
    for x in x_cols:
        p2.draw_line((x, y_rows[0]), (x, y_rows[-1]))

    table_cells = [
        ["Fault Code", "Trigger Condition", "Corrective Action"],
        ["F-012", "Buchholz Gas Trip", "Sample gas & check conservator"],
        ["ERR-404", "WTI Sensor Open Loop", "Inspect RTD terminal block"],
    ]
    for r_idx, row in enumerate(table_cells):
        for c_idx, cell_text in enumerate(row):
            p2.insert_text(
                (x_cols[c_idx] + 6, y_rows[r_idx] + 20),
                cell_text,
                fontsize=9,
                fontname="cour",
            )

    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def _create_manual_chunks(entries) -> list[ManualChunk]:
    """Helper building verified ManualChunk records for fault retrieval accuracy tests."""
    chunks = []
    for idx, entry in enumerate(entries):
        text = entry["text"]
        chunks.append(
            ManualChunk(
                chunk_id=entry["chunk_id"],
                text=text,
                manual_id=entry["manual_id"],
                filename=entry["filename"],
                manual_title=entry["manual_title"],
                page_num=entry["page_num"],
                chunk_index=idx,
                manufacturer=entry["manufacturer"],
                asset_type=entry["asset_type"],
                section_header=entry.get("section_header", "Troubleshooting"),
                has_table=False,
                token_count=max(1, count_tokens(text)),
                metadata={
                    "manual_id": entry["manual_id"],
                    "filename": entry["filename"],
                    "document_name": entry["filename"],
                    "manual_title": entry["manual_title"],
                    "page_num": entry["page_num"],
                    "chunk_index": idx,
                    "manufacturer": entry["manufacturer"],
                    "asset_type": entry["asset_type"],
                    "section_header": entry.get("section_header", "Troubleshooting"),
                    "has_table": False,
                    "token_count": max(1, count_tokens(text)),
                },
            )
        )
    return chunks


# ==============================================================================
# 1. PyMuPDF Parser Tests
# ==============================================================================

def test_pdf_parser_extracts_text_tables_and_provenance():
    """Verify PyMuPDF parser extracts text, Markdown tables, fault codes, and provenance."""
    pdf_bytes = _build_pdf_bytes_with_table()
    parser = PDFManualParser()

    parsed = parser.parse_bytes(
        pdf_bytes=pdf_bytes,
        filename="ABB_TrafoStar_Manual.pdf",
        manual_id="ABB-TRAFO-01",
        manufacturer="ABB",
        asset_type="transformer",
        manual_title="ABB TrafoStar 220kV Manual",
    )

    assert parsed.manual_id == "ABB-TRAFO-01"
    assert parsed.filename == "ABB_TrafoStar_Manual.pdf"
    assert parsed.manual_title == "ABB TrafoStar 220kV Manual"
    assert parsed.manufacturer == "ABB"
    assert parsed.total_pages == 2
    assert len(parsed.pages) == 2

    p1 = parsed.pages[0]
    assert p1.page_num == 1
    assert "F-012" in p1.fault_codes
    assert "TrafoStar" in p1.model_numbers
    assert "Buchholz relay" in p1.text

    p2 = parsed.pages[1]
    assert p2.page_num == 2
    assert len(p2.tables) >= 1
    md = p2.tables[0].to_markdown()
    assert "F-012" in md
    assert "ERR-404" in md


def test_pdf_parser_on_real_abb_and_siemens_manuals():
    """Verify PDFManualParser against real ABB & Siemens manuals if present in workspace."""
    parser = PDFManualParser()

    if ABB_MANUAL_PATH.exists():
        abb_parsed = parser.parse_file(
            ABB_MANUAL_PATH,
            manual_id="ABB-DIST-TRAFO-01",
            manual_title="ABB Distribution Transformer Manual",
            max_pages=5,
        )
        assert abb_parsed.manual_id == "ABB-DIST-TRAFO-01"
        assert abb_parsed.filename == ABB_MANUAL_PATH.name
        assert abb_parsed.manufacturer == "ABB"
        assert len(abb_parsed.pages) == 5
        assert all(p.page_num >= 1 and p.manual_id == "ABB-DIST-TRAFO-01" for p in abb_parsed.pages)

    if SIEMENS_MANUAL_PATH.exists():
        siemens_parsed = parser.parse_file(
            SIEMENS_MANUAL_PATH,
            manual_id="SIEMENS-8DA10-GIS-01",
            manufacturer="Siemens",
            asset_type="switchgear",
            manual_title="Siemens 8DA10 GIS Manual",
            max_pages=5,
        )
        assert siemens_parsed.manual_id == "SIEMENS-8DA10-GIS-01"
        assert siemens_parsed.filename == SIEMENS_MANUAL_PATH.name
        assert len(siemens_parsed.pages) == 5


# ==============================================================================
# 2. Recursive 500-Token Chunker Tests
# ==============================================================================

def test_recursive_chunker_500_tokens_and_50_overlap():
    """Verify 500-token chunk window, 50-token overlap, and strict metadata retention."""
    chunker = RecursiveManualChunker(chunk_size_tokens=500, chunk_overlap_tokens=50)
    assert chunker.chunk_size_tokens == 500
    assert chunker.chunk_overlap_tokens == 50

    # Generate ~1,250 token technical passage across multiple sentences
    sentences = [
        f"Step {i}: Inspect substation GIS breaker chamber SF6 gas density gauge and verify 0.45 MPa nominal pressure."
        for i in range(1, 75)
    ]
    long_text = " ".join(sentences)
    assert count_tokens(long_text) > 1000

    chunks = chunker.chunk_text_with_metadata(
        text=long_text,
        manual_id="SIEMENS-8DA10-GIS-01",
        filename="861-96019-en-07-11-17.pdf",
        page_num=48,
        manual_title="Siemens 8DA10 GIS Manual",
        manufacturer="Siemens",
        asset_type="switchgear",
    )

    assert len(chunks) >= 3
    for chunk in chunks:
        assert chunk.token_count <= 500
        assert chunk.manual_id == "SIEMENS-8DA10-GIS-01"
        assert chunk.filename == "861-96019-en-07-11-17.pdf"
        assert chunk.manual_title == "Siemens 8DA10 GIS Manual"
        assert chunk.page_num == 48
        assert chunk.metadata["manual_id"] == "SIEMENS-8DA10-GIS-01"
        assert chunk.metadata["filename"] == "861-96019-en-07-11-17.pdf"
        assert chunk.metadata["page_num"] == 48

    # Verify token overlap exists between consecutive chunks
    first_tail_words = set(chunks[0].text.split()[-15:])
    second_head_words = set(chunks[1].text.split()[:25])
    assert len(first_tail_words & second_head_words) > 0


def test_recursive_chunker_enforces_required_provenance():
    """Verify chunker raises ValueError when manual_id, filename, or valid page_num is missing."""
    chunker = RecursiveManualChunker()

    with pytest.raises(ValueError, match="manual_id"):
        chunker.chunk_text_with_metadata("Valid text", manual_id="", filename="a.pdf", page_num=1)

    with pytest.raises(ValueError, match="filename"):
        chunker.chunk_text_with_metadata("Valid text", manual_id="M1", filename="  ", page_num=1)

    with pytest.raises(ValueError, match="page_num"):
        chunker.chunk_text_with_metadata("Valid text", manual_id="M1", filename="a.pdf", page_num=0)


# ==============================================================================
# 3. BM25Okapi Index & Fault Code / Model Number Retrieval Tests
# ==============================================================================

def test_bm25_exact_fault_code_and_model_number_matching():
    """Verify BM25Okapi prioritizes exact fault codes (F-012, 87T) and OEM model IDs (8DA10, SM6)."""
    corpus = _create_manual_chunks([
        {
            "chunk_id": "abb_p31_c0",
            "manual_id": "ABB-DIST-TRAFO-01",
            "filename": "abb_trafo.pdf",
            "manual_title": "ABB Distribution Transformer Manual",
            "page_num": 31,
            "manufacturer": "ABB",
            "asset_type": "transformer",
            "text": "Fault code F-012 indicates Buchholz relay gas trip > 250 cm3. Isolate transformer immediately.",
        },
        {
            "chunk_id": "siemens_p48_c0",
            "manual_id": "SIEMENS-8DA10-GIS-01",
            "filename": "siemens_8da10.pdf",
            "manual_title": "Siemens 8DA10 GIS Manual",
            "page_num": 48,
            "manufacturer": "Siemens",
            "asset_type": "switchgear",
            "text": "Model 8DA10 switchgear SF6 gas pressure lockout threshold is 0.38 MPa on density monitor.",
        },
        {
            "chunk_id": "schneider_p19_c0",
            "manual_id": "SCHNEIDER-SM6-MV-01",
            "filename": "schneider_sm6.pdf",
            "manual_title": "Schneider SM6 Switchboard Manual",
            "page_num": 19,
            "manufacturer": "Schneider Electric",
            "asset_type": "switchboard",
            "text": "Schneider SM6 cubicle with VIP400 self-powered relay earthing switch mechanical interlock check.",
        },
        {
            "chunk_id": "ge_p74_c0",
            "manual_id": "GE-MULTILIN-01",
            "filename": "ge_ur.pdf",
            "manual_title": "GE Multilin UR Series Manual",
            "page_num": 74,
            "manufacturer": "GE",
            "asset_type": "protection_relay",
            "text": "Element 87T transformer differential protection second harmonic restraint 15% setting.",
        },
    ])

    tokens = tokenize_technical_text("Fault F-012 on 8DA10 and 50/51N")
    assert "f-012" in tokens
    assert "8da10" in tokens
    assert "50/51n" in tokens

    bm25 = BM25Retriever(corpus)
    assert bm25.count() == 4

    res_f012 = bm25.search("F-012", top_k=2)
    assert res_f012[0].chunk_id == "abb_p31_c0"

    res_8da10 = bm25.search("8DA10 density monitor", top_k=2)
    assert res_8da10[0].chunk_id == "siemens_p48_c0"

    res_vip400 = bm25.search("SM6 VIP400 interlock", top_k=2)
    assert res_vip400[0].chunk_id == "schneider_p19_c0"

    # Metadata filter verification
    res_filtered = bm25.search("protection", top_k=5, filter_dict={"manufacturer": "GE"})
    assert len(res_filtered) == 1
    assert res_filtered[0].chunk_id == "ge_p74_c0"


# ==============================================================================
# 4. Hybrid Retrieval (ChromaDB + BM25 + RRF) Accuracy Tests
# ==============================================================================

def test_hybrid_rrf_retrieval_accuracy_on_electrical_fault_queries(hybrid_retriever: HybridRetriever):
    """Verify hybrid search accurately retrieves top-k chunks for electrical fault queries."""
    chunks = _create_manual_chunks([
        {
            "chunk_id": "abb_p27",
            "manual_id": "ABB-DIST-TRAFO-01",
            "filename": "ABB_DIST_TRAFO_01.pdf",
            "manual_title": "ABB Distribution Transformer Manual",
            "page_num": 27,
            "manufacturer": "ABB",
            "asset_type": "transformer",
            "text": "High Oil Temperature Indicator (OTI) alarm triggers ONAF cooling fans at 85 C. Check insulating oil BDV > 50 kV.",
        },
        {
            "chunk_id": "abb_p31",
            "manual_id": "ABB-DIST-TRAFO-01",
            "filename": "ABB_DIST_TRAFO_01.pdf",
            "manual_title": "ABB Distribution Transformer Manual",
            "page_num": 31,
            "manufacturer": "ABB",
            "asset_type": "transformer",
            "text": "Fault Code F-012: Buchholz relay gas accumulation trip exceeding 250 cm3. Extract gas from petcock and inspect internal arcing.",
        },
        {
            "chunk_id": "siemens_p48",
            "manual_id": "SIEMENS-8DA10-GIS-01",
            "filename": "861-96019-en-07-11-17.pdf",
            "manual_title": "Siemens 8DA10 GIS Manual",
            "page_num": 48,
            "manufacturer": "Siemens",
            "asset_type": "switchgear",
            "text": "Siemens 8DA10 GIS SF6 low gas pressure alarm and stage-2 lockout at 0.38 MPa. Isolate feeder breaker prior to top-up.",
        },
        {
            "chunk_id": "schneider_p19",
            "manual_id": "SCHNEIDER-SM6-MV-01",
            "filename": "SM6_Manual.pdf",
            "manual_title": "Schneider SM6 Switchboard Manual",
            "page_num": 19,
            "manufacturer": "Schneider Electric",
            "asset_type": "switchboard",
            "text": "Schneider SM6 VIP400 relay and earthing switch mechanical interlock failure: verify VPIS voltage indicator and key padlock.",
        },
        {
            "chunk_id": "ge_p74",
            "manual_id": "GE-MULTILIN-01",
            "filename": "GE_Multilin_UR.pdf",
            "manual_title": "GE Multilin UR Series Manual",
            "page_num": 74,
            "manufacturer": "GE",
            "asset_type": "protection_relay",
            "text": "87T transformer differential protection false trip during energization: verify 2nd harmonic inrush restraint (15%) and CT polarity.",
        },
    ])

    indexed = hybrid_retriever.index_chunks(chunks)
    assert indexed == 5

    fault_queries = [
        ("F-012 Buchholz relay gas accumulation trip", "abb_p31", "[ABB Distribution Transformer Manual, Page 31]"),
        ("8DA10 SF6 gas pressure lockout 0.38 MPa", "siemens_p48", "[Siemens 8DA10 GIS Manual, Page 48]"),
        ("Schneider SM6 VIP400 earthing switch interlock", "schneider_p19", "[Schneider SM6 Switchboard Manual, Page 19]"),
        ("87T differential false trip harmonic restraint", "ge_p74", "[GE Multilin UR Series Manual, Page 74]"),
    ]

    for query, expected_id, expected_citation in fault_queries:
        resp = hybrid_retriever.search(query=query, top_k=3)
        assert len(resp.results) >= 1
        top_hit = resp.results[0]
        assert top_hit.chunk_id == expected_id
        assert top_hit.citation == expected_citation
        assert expected_citation in resp.formatted_context
        assert top_hit.rrf_score > 0.0


def test_rrf_fusion_boosts_consensus_documents():
    """Verify RRF assigns higher combined score when a document ranks well in both Dense and BM25."""
    dense = [
        {"chunk_id": "doc_only_dense", "text": "a", "score": 0.92, "rank": 1, "metadata": {"manual_id": "M1", "filename": "m1.pdf", "page_num": 1}},
        {"chunk_id": "doc_consensus", "text": "b", "score": 0.88, "rank": 2, "metadata": {"manual_id": "M1", "filename": "m1.pdf", "page_num": 2}},
    ]
    from src.rag.bm25_retriever import BM25SearchResult
    bm25 = [
        BM25SearchResult(chunk_id="doc_consensus", text="b", score=12.5, rank=1, metadata={"manual_id": "M1", "filename": "m1.pdf", "page_num": 2}),
        BM25SearchResult(chunk_id="doc_only_bm25", text="c", score=9.0, rank=2, metadata={"manual_id": "M1", "filename": "m1.pdf", "page_num": 3}),
    ]

    fused = HybridRetriever.reciprocal_rank_fusion(dense, bm25, rrf_k=60)
    assert fused[0].chunk_id == "doc_consensus"
    assert fused[0].dense_rank == 2
    assert fused[0].bm25_rank == 1
    expected_score = round(1.0 / (60 + 2) + 1.0 / (60 + 1), 6)
    assert fused[0].rrf_score == pytest.approx(expected_score, abs=1e-6)


def test_hybrid_bm25_sync_from_persisted_chromadb(temp_chroma_dir):
    """Verify a fresh HybridRetriever rebuilds its BM25 index automatically from ChromaDB."""
    store_1 = VectorStoreManager(
        persist_directory=temp_chroma_dir,
        collection_name="persisted_col",
        embedder=MockEmbedder(dimension=64),
    )
    h1 = HybridRetriever(vector_store=store_1)
    h1.index_chunks(
        _create_manual_chunks([
            {
                "chunk_id": "persisted_1",
                "manual_id": "SIEMENS-8DA10",
                "filename": "8DA10.pdf",
                "manual_title": "Siemens 8DA10 Manual",
                "page_num": 204,
                "manufacturer": "Siemens",
                "asset_type": "switchgear",
                "text": "Klueber Isoflex Topas L32 lubrication required for jammed vacuum breaker shaft latch.",
            }
        ])
    )

    # New instance pointing to same persisted ChromaDB directory
    store_2 = VectorStoreManager(
        persist_directory=temp_chroma_dir,
        collection_name="persisted_col",
        embedder=MockEmbedder(dimension=64),
    )
    h2 = HybridRetriever(vector_store=store_2, auto_sync_bm25=True)
    assert h2.bm25.count() == 1

    res = h2.search("Isoflex Topas L32 vacuum breaker", top_k=1)
    assert res.results[0].chunk_id == "persisted_1"
    assert res.results[0].citation == "[Siemens 8DA10 Manual, Page 204]"


# ==============================================================================
# 5. Citation Provenance Formatter Tests
# ==============================================================================

def test_citation_formatter_provenance_and_strict_validation():
    """Verify CitationFormatter outputs `[Manual Name, Page X]` and rejects incomplete metadata."""
    valid_meta = {
        "manual_id": "ABB-DIST-TRAFO-01",
        "filename": "ABB_Manual.pdf",
        "manual_title": "ABB Distribution Transformer Manual",
        "page_num": 27,
        "manufacturer": "ABB",
        "asset_type": "transformer",
    }

    checked = validate_provenance(valid_meta)
    assert checked["manual_id"] == "ABB-DIST-TRAFO-01"
    assert checked["filename"] == "ABB_Manual.pdf"
    assert checked["page_num"] == 27

    cit_tag = CitationFormatter.format_inline_citation(valid_meta)
    assert cit_tag == "[ABB Distribution Transformer Manual, Page 27]"

    ctx = CitationFormatter.format_context(
        [
            {
                "text": "Conduct oil BDV dielectric strength verification >= 50 kV.",
                "rrf_score": 0.032,
                "dense_score": 0.89,
                "bm25_score": 11.2,
                "metadata": valid_meta,
            }
        ]
    )
    assert "[ABB Distribution Transformer Manual, Page 27]" in ctx
    assert "Verified Sources:" in ctx

    # Invalid metadata must raise ProvenanceValidationError
    with pytest.raises(ProvenanceValidationError):
        validate_provenance({"filename": "x.pdf", "page_num": 1})

    with pytest.raises(ProvenanceValidationError):
        validate_provenance({"manual_id": "M1", "page_num": 1})

    with pytest.raises(ProvenanceValidationError):
        validate_provenance({"manual_id": "M1", "filename": "x.pdf", "page_num": 0})


# ==============================================================================
# 6. Performance Benchmark Test: < 200ms Across 10,000 Indexed Chunks
# ==============================================================================

def test_hybrid_search_latency_under_200ms_across_10000_chunks(temp_chroma_dir):
    """
    Constraint check: Hybrid search latency must remain under 200ms across 10,000 indexed chunks.
    """
    store = VectorStoreManager(
        persist_directory=temp_chroma_dir,
        collection_name="benchmark_10k_collection",
        embedder=MockEmbedder(dimension=384),
    )
    retriever = HybridRetriever(vector_store=store, rrf_k=60)

    # Generate 10,000 chunks fast without calling slow per-chunk Pydantic loops unnecessarily
    total_chunks = 10_000
    batch_size = 1000
    oems = ["ABB", "Siemens", "Schneider Electric", "GE", "Hitachi Energy"]
    asset_types = ["transformer", "switchgear", "switchboard", "protection_relay", "circuit_breaker"]

    all_bm25_records = []
    for start in range(0, total_chunks, batch_size):
        ids = []
        docs = []
        metas = []
        for i in range(start, start + batch_size):
            oem = oems[i % len(oems)]
            atype = asset_types[i % len(asset_types)]
            page_num = (i % 250) + 1
            manual_id = f"{oem.upper().replace(' ', '-')}-MANUAL-{(i % 10) + 1:02d}"
            filename = f"{manual_id}.pdf"
            title = f"{oem} Substation Equipment Manual {(i % 10) + 1:02d}"

            if i == 7777:
                text = (
                    "CRITICAL FAULT CODE F-999: Siemens 8DA10 GIS primary busbar SF6 gas density "
                    "lockout at 0.37 MPa requiring immediate breaker isolation and emergency venting."
                )
            else:
                text = (
                    f"Section {i % 50}.{(i % 9) + 1} operational inspection procedure for {oem} {atype} "
                    f"unit batch {i}. Verify insulation resistance, auxiliary contact continuity, and cooling fan."
                )

            meta = {
                "manual_id": manual_id,
                "filename": filename,
                "document_name": filename,
                "manual_title": title,
                "manufacturer": oem,
                "asset_type": atype,
                "page_num": page_num,
                "chunk_index": i,
                "section_header": f"Section {i % 50}",
                "has_table": False,
                "token_count": 26,
            }
            cid = f"bench_{i:05d}"
            ids.append(cid)
            docs.append(text)
            metas.append(meta)
            all_bm25_records.append({"chunk_id": cid, "text": text, "metadata": meta})

        embeddings = store.embedder.embed_documents(docs)
        store.collection.upsert(ids=ids, embeddings=embeddings, documents=docs, metadatas=metas)

    retriever.bm25.build_index(all_bm25_records)
    assert store.count() == 10_000
    assert retriever.bm25.count() == 10_000

    # Warm-up query (HNSW cold page load)
    _ = retriever.search("substation insulation resistance inspection", top_k=5)

    # Measured hybrid query for exact target chunk inside 10,000 chunks
    latencies = []
    for _ in range(5):
        resp = retriever.search("F-999 Siemens 8DA10 SF6 density lockout 0.37 MPa", top_k=5)
        assert resp.total_indexed_chunks == 10_000
        assert resp.results[0].chunk_id == "bench_07777"
        latencies.append(resp.latency_ms)

    avg_latency_ms = sum(latencies) / len(latencies)
    max_latency_ms = max(latencies)
    print(f"\n10k Hybrid Search Benchmark -> Avg: {avg_latency_ms:.2f}ms, Max: {max_latency_ms:.2f}ms")
    assert avg_latency_ms < 200.0
    assert max_latency_ms < 200.0
