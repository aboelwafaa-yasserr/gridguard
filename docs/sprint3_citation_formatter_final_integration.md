# Sprint 3 — المرحلة الأخيرة: Citation Formatter & Final Integration Testing

**النطاق:** إنهاء Sprint 3 عبر مراجعة/تقوية مُنسّق الاستشهادات واختبار التكامل الكامل لمحرك RAG.
**قيود مُلتزَم بها:** لم يُعَد بناء Hybrid Retrieval Engine، ولم تُغيَّر خوارزمية **RRF**، ولم يتغيّر إعداد الإنتاج **ONNX**.

---

## 1. الملخص التنفيذي

- مُنسّق الاستشهادات ([citation_formatter.py](file:///d:/AI/First-semester-evel-4/AI-Dept-Project/gridguard/ai-service/src/rag/citation_formatter.py)) مُراجَع ومُتقَن، مع تحسين واحد: **رفض أرقام الصفحات العشرية غير الصحيحة** بدل اقتطاعها بصمت (كان `3.5` يُقتطع إلى `3` فيُنتج استشهادًا لصفحة خاطئة).
- أُضيف ملف اختبار شامل جديد [test_citation_formatter.py](file:///d:/AI/First-semester-evel-4/AI-Dept-Project/gridguard/ai-service/tests/test_citation_formatter.py) يغطّي تنسيق الاستشهاد **وتكاملًا كاملًا بـ ONNX** على كتيّبَي ABB وSiemens الحقيقيين.
- **جميع اختبارات RAG ناجحة: 61 passed** (بما فيها 16 اختبارًا جديدًا).
- لم تُمَس خوارزمية RRF ولا إعداد ONNX الإنتاجي (مُثبَت بـ git diff أدناه).

---

## 2. الملفات المنشأة / المعدّلة (هذه المرحلة)

| الملف | النوع | الوصف |
|---|---|---|
| `ai-service/tests/test_citation_formatter.py` | **جديد** | 16 اختبارًا: وحدة المُنسّق + تكامل ONNX كامل. |
| `ai-service/src/rag/citation_formatter.py` | **معدّل (+4 أسطر)** | رفض `page_num` العشري غير الصحيح بدل اقتطاعه. |

> ملفات مراحل سابقة (لم تُعَد المسّ الآن): `embedder.py`, `vector_store.py`, `config.py`, `hybrid_search.py` (إضافات تشخيص قراءة فقط), `parser.py`, `tests/test_retrieval_accuracy.py`, `docs/sprint3_embedding_model_decision.md`.

---

## 3. مراجعة Citation Formatter (المطلب 1)

| المطلوب | الحالة | الدليل |
|---|---|---|
| عرض اسم الدليل الصحيح | ✅ | `manual_name = metadata["manual_title"] or filename` → `[ABB Distribution Transformer Manual, Page 15]`. |
| عرض رقم الصفحة الصحيح | ✅ | `page_num` يُتحقق أنه عدد صحيح ≥ 1؛ **الآن يرفض العشري غير الصحيح**. |
| استخدام `manual_id` و`filename` كـ provenance | ✅ | تظهر في `format_chunk` كـ `manual_id=...` و`file=...`، وفي `Citation.document_name`. |
| التنسيق `[Manual Name, Page X]` | ✅ | `format_inline_citation` و`format_context` (قائمة "Verified Sources:" مُلخّصة بلا تكرار). |
| التعامل الآمن مع metadata الناقصة | ✅ | `validate_provenance` يرفع `ProvenanceValidationError` ولا يُختلق مصدر أبدًا. |

**التحسين المُضاف:** منع اقتطاع `page_num` العشري (مثل `3.5` → `3`) الذي كان ينتج استشهادًا لصفحة غير صحيحة؛ يُرفض الآن صراحةً.

---

## 4. سلامة نتائج `HybridRetriever.search()` (المطلب 2)

مؤكَّد ومختبر أن كل نتيجة تحتفظ بـ:
- **النص الأصلي** — مطابقة حرفية مع المستند المخزَّن في ChromaDB (`collection.get(ids=[chunk_id])` = `result.text`).
- **درجات البحث** — `rrf_score`، `dense_score`، `bm25_score`، و`dense_rank`/`bm25_rank`.
- **ترتيب النتائج** — تنازلي فعليًا حسب `rrf_score`.
- **بيانات المصدر** — `metadata` كامل (`manual_id`, `filename`, `document_name`, `page_num`, `manual_title`, ...) و`citation` منسّق، و`citations` (Pydantic) بطول مطابق للنتائج.

---

## 5. اختبارات Citation Formatter (المطلب 3)

| الحالة المطلوبة | الاختبار |
|---|---|
| ABB Manual | `test_inline_citation_abb_manual` |
| Siemens Manual | `test_inline_citation_siemens_manual` |
| أكثر من مصدر في نفس الإجابة | `test_format_context_with_multiple_sources_and_deduplication` (مصدران، إزالة تكرار) |
| Metadata ناقصة | `test_missing_metadata_raises_and_never_fabricates_source` |
| رقم صفحة غير صالح | `test_invalid_page_number_is_rejected` (`0, -3, "N/A", None, 3.5`) |
| منع مصدر غير مرتبط بالـ Chunk | `test_citation_never_borrows_another_chunks_source` + `test_format_context_refuses_chunk_without_provenance` |
| إضافية | `test_inline_citation_uses_filename_when_requested`، `test_inline_citation_falls_back_to_filename_when_title_absent`، `test_format_chunk_preserves_text_and_scores`، `test_to_citations_maps_provenance_to_pydantic_schema` |

---

## 6. اختبار التكامل الكامل بـ ONNX (المطلبان 4 و5)

- **المسار المُختبر:** PDF Parser → Chunker → Vector Store → Dense + BM25 → RRF → Citation Formatter، على كتيّبَي **ABB** و**Siemens** الحقيقيين بمُضمِّن **ONNX `all-MiniLM-L6-v2` (384-dim)** — بلا أي `MockEmbedder`.
- **عدم خلط النماذج:** `test_query_and_document_embeddings_come_from_same_model` يتحقق أن أبعاد vectorys الوثائق والاستعلام = 384، وأن metadata الفهرس تسجّل `embedding_model=all-MiniLM-L6-v2` و`embedding_dimension=384`، وأن **كل** المتجهات المخزَّنة 384-dim. و`test_real_index_rejects_different_embedding_model` يثبت رفض فتح نفس الفهرس بمُضمِّن 768-dim عبر `EmbeddingModelMismatchError`.

---

## 7. نتائج جميع اختبارات RAG (المطلب 6)

الأمر (من **جذر المستودع**):
```
gridguard\Scripts\python.exe -m pytest ai-service/tests -q
```

| الملف | عدد الاختبارات | النتيجة |
|---|---:|---|
| `tests/test_citation_formatter.py` (جديد) | 16 | ✅ |
| `tests/test_hybrid_retrieval.py` | 10 | ✅ |
| `tests/test_retrieval_accuracy.py` | 7 | ✅ |
| `tests/test_vector_store.py` | 20 | ✅ |
| `tests/test_manual_ingest.py` | 8 | ✅ |
| **المجموع** | **61** | **61 passed in 301.76s** |

لم تُحذف أو تُضعَف أي اختبار قائم؛ الاختبارات الجديدة مضافة فقط.

---

## 8. أمثلة فعلية للاستشهادات (المطلب 8)

مخرجات تشغيل اختبار التكامل مباشرةً (ONNX على الكتيّبين الحقيقيين):

| الاستعلام | الاستشهاد الناتج |
|---|---|
| `buchholz relay connected between the transformer tank and the conservator` | **`[ABB Distribution Transformer Manual, Page 17]`** |
| `density monitor indications and control elements WEGA` | **`[Siemens 8DA10 GIS Manual, Page 4]`** |

(تُطبع فعليًا عبر `pytest -s`.)

---

## 9. إثبات صحة provenance (المطلب 8)

- `test_every_result_traces_to_real_pdf_and_correct_page`: لكل نتيجة عبر عدة استعلامات —
  - `manual_id` ∈ الكتيّبات المفهرسة؛
  - `filename` يساوي اسم ملف PDF الحقيقي؛
  - `page_num` ضمن النطاق وموجود فعليًا كصفحة مُحلَّلة؛
  - `chunk_id` يطابق النمط `{manual_id}_p{page}_{…}` (ربط حتمي بالمصدر)؛
  - **نص الـ chunk متأتٍّ فعلًا من نص/جداول تلك الصفحة** (تداخل tokens ≥ 60%)؛
  - الاستشهاد يشير إلى نفس manual+page الخاصة بالنتيجة.
- `test_search_results_preserve_original_text_scores_order_and_source`: تطابق حرفي بين النص المخزَّن والناتج.
- عند إعادة فهرسة الإنتاج (مرحلة سابقة): **0 مخالفة provenance** على 421 chunk.

---

## 10. المشكلات المتبقية

1. **`test_manual_ingest.py` مسارات نسبية لجذر المستودع** — يفشل إذا شُغِّل من `ai-service/` (CWD)، وينجح من الجذر. مشكلة قائمة سابقًا وليست من هذه المرحلة (لم أعدّلها التزامًا بعدم المساس بالاختبارات القائمة).
2. **`test_data_pipeline.py` يجمع 0 اختبارات** (ملف يحتوي فقط `from tests.test_data_pipeline import *`). مشكلة قائمة، خارج نطاق RAG، لم أعدّلها.
3. **`google.generativeai` مهجورة** (`FutureWarning`) — تؤثر فقط عند استخدام مزوّد Gemini البديل؛ الإنتاج يستخدم ONNX.
4. **كتيّبا ABB وSiemens لا يحويان جداول fault codes حقيقية** (كما وُرصد سابقًا)؛ تغطية مطابقة أكواد الأعطال الحرفية تكون عبر BM25.

---

## 11. تأكيد عدم تغيير RRF وإعداد ONNX الإنتاجي

- **RRF:** دالة `reciprocal_rank_fusion` لم يطرأ عليها أي تغيير — `git diff` على `hybrid_search.py` يُظهر فقط **إضافات** `search_diagnostics`/`HybridSearchDiagnostics` (سطح تشخيصي للقراءة فقط من مرحلة سابقة يستدعي نفس دالة الدمج دون تعديلها). الصيغة `score(d)=w_d/(k+rank_d)+w_b/(k+rank_b)` و`DEFAULT_RRF_K=60` كما هي.
- **إعداد ONNX الإنتاجي:** `ai-service/.env` ما زال `EMBEDDING_PROVIDER="onnx"`، و`src/config.py` لم يُعدَّل في هذه المرحلة. لا تغيير في مزوّد/أبعاد الإنتاج.
- **التغيير الوحيد على كود الإنتاج في هذه المرحلة:** +4 أسطر في `citation_formatter.py` (رفض page_num العشري).
