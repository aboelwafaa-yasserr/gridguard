"""
GridGuard AI - PyMuPDF Technical Manual Parser (Sprint 3)
Student 4: AI Engineer 2 (RAG Assistant & Anomaly Detection)
Lane 2: AI Service (RAG & Stream)

Extracts text, structured Markdown tables, fault codes, model numbers, and
verified page-level provenance metadata (manual_id, filename, page_num) from
substation equipment manuals and OEM datasheets (ABB, Siemens, Schneider Electric).
"""

from pathlib import Path
import logging
import re
from typing import Any, Dict, List, Optional, Union
import pymupdf
from pydantic import BaseModel, Field, field_validator

from ..config import settings


logger = logging.getLogger(__name__)


OEM_PATTERNS: Dict[str, str] = {
    "abb": "ABB",
    "siemens": "Siemens",
    "schneider": "Schneider Electric",
    "hitachi": "Hitachi Energy",
    "ge": "GE",
}

ASSET_TYPE_PATTERNS: Dict[str, str] = {
    "transformer": "transformer",
    "trafo": "transformer",
    "switchgear": "switchgear",
    "gis": "switchgear",
    "switchboard": "switchboard",
    "circuit-breaker": "circuit_breaker",
    "circuit breaker": "circuit_breaker",
    "breaker": "circuit_breaker",
    "relay": "protection_relay",
    "multilin": "protection_relay",
    "relion": "protection_relay",
    "disconnector": "disconnector",
}

# Regex patterns to identify electrical fault codes & OEM equipment model numbers
FAULT_CODE_REGEX = re.compile(
    r"\b(?:[FE]-?\d{2,4}|ERR[-_ ]?\d{2,4}|ALM[-_ ]?\d{2,4}|87[TN]?|50BF|50/51N?|51G|67N?|27|59|81[OU]?)\b"
)
MODEL_NUMBER_REGEX = re.compile(
    r"\b(?:8DA10|8DN8|SM6|RM6|REL670|REC670|REF615|VIP400|VIP410|4MT3|4MU4|PASS[- ]?M00|UR[- ]?T60|TrafoStar|Resibloc)\b",
    re.IGNORECASE,
)


class ExtractedTable(BaseModel):
    """Structured table extracted from a technical manual page."""

    page_num: int = Field(..., ge=1)
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    markdown: str = ""

    def to_markdown(self) -> str:
        """Render extracted headers and rows into a clean Markdown table."""
        if self.markdown:
            return self.markdown
        if not self.headers and not self.rows:
            return ""

        cols = self.headers if self.headers else [
            f"Col_{i + 1}" for i in range(len(self.rows[0]) if self.rows else 0)
        ]
        if not cols:
            return ""

        header_line = "| " + " | ".join(
            str(c or "").replace("\n", " ").strip() for c in cols
        ) + " |"
        sep_line = "| " + " | ".join(["---"] * len(cols)) + " |"
        row_lines = [
            "| " + " | ".join(str(cell or "").replace("\n", " ").strip() for cell in row) + " |"
            for row in self.rows
        ]
        self.markdown = "\n".join([header_line, sep_line] + row_lines)
        return self.markdown


class ParsedPage(BaseModel):
    """Parsed page representation with strict provenance metadata."""

    manual_id: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    manual_title: str = Field(..., min_length=1)
    manufacturer: str = "Unknown"
    asset_type: str = "electrical_equipment"
    page_num: int = Field(..., ge=1)
    section_header: str = "General Section"
    text: str = ""
    tables: List[ExtractedTable] = Field(default_factory=list)
    fault_codes: List[str] = Field(default_factory=list)
    model_numbers: List[str] = Field(default_factory=list)

    @field_validator("manual_id", "filename", "manual_title")
    @classmethod
    def _validate_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Provenance field must be non-empty.")
        return cleaned


class ParsedManual(BaseModel):
    """Complete parsed PDF manual with verified document-level metadata."""

    manual_id: str = Field(..., min_length=1)
    filename: str = Field(..., min_length=1)
    manual_title: str = Field(..., min_length=1)
    manufacturer: str = "Unknown"
    asset_type: str = "electrical_equipment"
    file_path: str = ""
    total_pages: int = Field(..., ge=0)
    pages: List[ParsedPage] = Field(default_factory=list)
    tables_count: int = 0


class PDFManualParser:
    """
    PyMuPDF-powered parser for ABB, Siemens, Schneider Electric, GE, and Hitachi
    substation technical manuals and datasheets.
    """

    @staticmethod
    def infer_metadata(
        filename: str,
        file_path: Optional[Union[str, Path]] = None,
        manual_id: Optional[str] = None,
        manufacturer: Optional[str] = None,
        asset_type: Optional[str] = None,
        manual_title: Optional[str] = None,
    ) -> Dict[str, str]:
        """Infer normalized OEM, asset type, manual_id, and title when omitted."""
        clean_filename = Path(filename).name.strip()
        if not clean_filename:
            raise ValueError("filename is strictly required and cannot be empty.")

        search_ctx = f"{clean_filename} {file_path or ''}".lower()

        detected_oem = manufacturer.strip() if manufacturer and manufacturer.strip() else "Unknown"
        if detected_oem == "Unknown":
            for key, label in OEM_PATTERNS.items():
                if key in search_ctx:
                    detected_oem = label
                    break

        detected_asset = asset_type.strip() if asset_type and asset_type.strip() else "electrical_equipment"
        if detected_asset == "electrical_equipment":
            for key, label in ASSET_TYPE_PATTERNS.items():
                if key in search_ctx:
                    detected_asset = label
                    break

        stem = Path(clean_filename).stem
        resolved_manual_id = (
            manual_id.strip()
            if manual_id and manual_id.strip()
            else re.sub(r"[^A-Za-z0-9_-]+", "-", stem).strip("-").upper()
        )
        if not resolved_manual_id:
            raise ValueError("manual_id could not be resolved to a non-empty identifier.")

        resolved_title = (
            manual_title.strip()
            if manual_title and manual_title.strip()
            else stem.replace("_", " ").replace("-", " ").strip()
        )

        return {
            "manual_id": resolved_manual_id,
            "filename": clean_filename,
            "manual_title": resolved_title or clean_filename,
            "manufacturer": detected_oem,
            "asset_type": detected_asset,
        }

    @staticmethod
    def detect_section_header(text: str) -> str:
        """Infer a clean section heading from the top lines of a page."""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        patterns = (
            r"^([0-9]+(?:\.[0-9]+)*\s+[A-Za-z][A-Za-z0-9\s/-]{2,60})$",
            r"^(Section\s+[0-9]+.*)$",
            r"^(Chapter\s+[0-9]+.*)$",
            r"^([A-Z][A-Z0-9\s/-]{4,45})$",
        )
        for line in lines[:5]:
            for pat in patterns:
                if re.match(pat, line, re.IGNORECASE):
                    return line
        return lines[0][:80] if lines else "General Section"

    @staticmethod
    def extract_technical_entities(text: str) -> Dict[str, List[str]]:
        """Extract exact electrical fault codes and OEM model numbers from page text."""
        faults = sorted(set(FAULT_CODE_REGEX.findall(text)))
        models = sorted({m.strip() for m in MODEL_NUMBER_REGEX.findall(text)})
        return {"fault_codes": faults, "model_numbers": models}

    @staticmethod
    def _extract_tables_from_page(
        page: pymupdf.Page,
        page_num: int,
        max_rows: Optional[int] = None,
    ) -> List[ExtractedTable]:
        """
        Extract structured tables from a PyMuPDF page and convert to Markdown.

        Hardened against pathological OEM PDF layouts:
          - `use_layout=False` skips PyMuPDF's slow ONNX layout model (get_layout()),
            which is extremely slow and can hang on large vector-heavy manuals.
          - Table *detection* and each individual table *extraction* are isolated, so a
            single irregular table never aborts text/metadata extraction for the page.
          - Oversized tables (above `max_rows`) are skipped to bound memory/latency.

        Text and page-level provenance extraction are performed by the caller and are
        never affected by a table-extraction failure.
        """
        extracted: List[ExtractedTable] = []
        row_limit = max_rows if max_rows is not None else settings.TABLE_EXTRACTION_MAX_ROWS

        try:
            finder = page.find_tables(use_layout=False)
        except Exception as exc:  # noqa: BLE001 - degrade gracefully to text-only
            logger.warning("Table detection failed on page %s: %s", page_num, exc)
            return extracted

        if not finder or not finder.tables:
            return extracted

        for table in finder.tables:
            try:
                raw_rows = table.extract()
                if not raw_rows:
                    continue
                if row_limit and len(raw_rows) > row_limit:
                    logger.debug(
                        "Skipping oversized table (%d rows) on page %s.",
                        len(raw_rows),
                        page_num,
                    )
                    continue
                headers = [str(cell or "").strip() for cell in raw_rows[0]]
                rows = [
                    [str(cell or "").strip() for cell in row]
                    for row in raw_rows[1:]
                ]
                if any(headers) or any(any(r) for r in rows):
                    tbl = ExtractedTable(page_num=page_num, headers=headers, rows=rows)
                    tbl.to_markdown()
                    extracted.append(tbl)
            except Exception as exc:  # noqa: BLE001 - isolate per-table failures
                logger.warning("Skipping unparsable table on page %s: %s", page_num, exc)
                continue

        return extracted

    def _parse_document(
        self,
        doc: pymupdf.Document,
        meta: Dict[str, str],
        file_path: str = "",
        max_pages: Optional[int] = None,
        extract_tables: bool = True,
    ) -> ParsedManual:
        """Parse an opened PyMuPDF document into verified ParsedPage objects."""
        total_pages = len(doc)
        pages_to_read = min(total_pages, max_pages) if max_pages else total_pages

        parsed_pages: List[ParsedPage] = []
        tables_count = 0

        for idx in range(pages_to_read):
            page = doc[idx]
            page_num = idx + 1
            raw_text = (page.get_text("text") or "").strip()
            section_header = self.detect_section_header(raw_text)
            tables = (
                self._extract_tables_from_page(page, page_num)
                if (extract_tables and settings.EXTRACT_TABLES_ENABLED)
                else []
            )
            tables_count += len(tables)

            combined_for_entities = raw_text + "\n" + "\n".join(t.to_markdown() for t in tables)
            entities = self.extract_technical_entities(combined_for_entities)

            parsed_pages.append(
                ParsedPage(
                    manual_id=meta["manual_id"],
                    filename=meta["filename"],
                    manual_title=meta["manual_title"],
                    manufacturer=meta["manufacturer"],
                    asset_type=meta["asset_type"],
                    page_num=page_num,
                    section_header=section_header,
                    text=raw_text,
                    tables=tables,
                    fault_codes=entities["fault_codes"],
                    model_numbers=entities["model_numbers"],
                )
            )

        return ParsedManual(
            manual_id=meta["manual_id"],
            filename=meta["filename"],
            manual_title=meta["manual_title"],
            manufacturer=meta["manufacturer"],
            asset_type=meta["asset_type"],
            file_path=file_path,
            total_pages=total_pages,
            pages=parsed_pages,
            tables_count=tables_count,
        )

    def parse_file(
        self,
        file_path: Union[str, Path],
        manual_id: Optional[str] = None,
        manufacturer: Optional[str] = None,
        asset_type: Optional[str] = None,
        manual_title: Optional[str] = None,
        max_pages: Optional[int] = None,
        extract_tables: bool = True,
    ) -> ParsedManual:
        """Parse a PDF manual from disk with verified provenance metadata."""
        path_obj = Path(file_path)
        if not path_obj.exists():
            raise FileNotFoundError(f"PDF manual file '{path_obj}' does not exist.")

        meta = self.infer_metadata(
            filename=path_obj.name,
            file_path=path_obj,
            manual_id=manual_id,
            manufacturer=manufacturer,
            asset_type=asset_type,
            manual_title=manual_title,
        )

        with pymupdf.open(path_obj) as doc:
            return self._parse_document(
                doc=doc,
                meta=meta,
                file_path=str(path_obj),
                max_pages=max_pages,
                extract_tables=extract_tables,
            )

    def parse_bytes(
        self,
        pdf_bytes: bytes,
        filename: str,
        manual_id: Optional[str] = None,
        manufacturer: Optional[str] = None,
        asset_type: Optional[str] = None,
        manual_title: Optional[str] = None,
        max_pages: Optional[int] = None,
        extract_tables: bool = True,
    ) -> ParsedManual:
        """Parse an in-memory PDF stream (e.g. FastAPI UploadFile) with verified metadata."""
        if not pdf_bytes:
            raise ValueError("Cannot parse empty PDF byte stream.")

        meta = self.infer_metadata(
            filename=filename,
            manual_id=manual_id,
            manufacturer=manufacturer,
            asset_type=asset_type,
            manual_title=manual_title,
        )

        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            return self._parse_document(
                doc=doc,
                meta=meta,
                file_path=filename,
                max_pages=max_pages,
                extract_tables=extract_tables,
            )
