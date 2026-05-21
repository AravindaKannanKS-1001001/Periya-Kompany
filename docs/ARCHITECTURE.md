# Architecture — Agentic Automator

## System overview

```
┌──────────────────────────────────────────────────────────────────┐
│                     svc_agents (P9)                              │
│  BasePlannerAgent  BaseToolCaller  BaseClarificationAgent  ...   │
└───────────────────────────┬──────────────────────────────────────┘
                            │ calls as tools
┌───────────────────────────▼──────────────────────────────────────┐
│  svc_rag (P8)     BaseRetriever  BaseQueryParser  BaseContext... │
└───────────────────────────┬──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│  svc_intelligence (P6+P7)  BaseConstraintEngine  BaseRanker  ... │
└───────────────────────────┬──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│  svc_storage (P5)  BaseDocumentStore  BaseVectorStore  BaseSearch│
└───────────────────────────┬──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│  svc_hitl (P4)     ValidationTask  HumanCorrection  Approval...  │
└───────────────────────────┬──────────────────────────────────────┘
                            │
┌───────────────────────────▼──────────────────────────────────────┐
│  svc_processing (P2+P3)  BaseParameterExtractor  BaseNormalizer  │
└───────────────────────────┬──────────────────────────────────────┘
                            │ consumes UnifiedDocument
┌───────────────────────────▼──────────────────────────────────────┐
│  svc_ingestion (P1)  ← ACTIVE PHASE                              │
│                                                                  │
│  PDFConnector → PDFInspector → ExtractionRouter                  │
│  → DoclingExtractor / OCRExtractor / hybrid                      │
│  → StructurePreserver → UnifiedDocument                          │
└──────────────────────────────────────────────────────────────────┘
```

## Architectural rules (invariants)

1. **PyMuPDF is inspection-only.** It opens PDFs for structural analysis but never extracts content semantics. All content understanding belongs to Docling.

2. **Docling is semantic-only.** Docling does not run on scanned PDFs. The router decides whether Docling is appropriate.

3. **OCR is router-controlled.** `OCR_ENABLED=false` disables OCR globally. OCR never fires on a PDF that has a native text layer unless the router explicitly requests it.

4. **UnifiedDocument is lossless.** Nothing is stripped from the output artifact. Future phases decide what to use.

5. **No engineering semantics in Phase 1.** `field_of_view`, `fps`, `pixel_size` are Phase 2 concerns. Phase 1 produces a universal content vessel.

6. **Stage isolation is sacred.** No stage imports from a downstream stage. All communication between stages is through typed models.

7. **Dependency injection everywhere.** All pipeline collaborators are constructor-injectable. No `import` inside methods for core dependencies.

8. **Service boundaries through interfaces.** Phases P2–P9 communicate exclusively through abstract base classes. No direct imports across service boundaries.

## Technology choices

| Concern | Technology | Why |
|---------|-----------|-----|
| PDF inspection | PyMuPDF | Fast, reliable, comprehensive page statistics |
| Semantic parsing | Docling | Layout-aware, table-aware, ML-backed |
| OCR | PaddleOCR | Open-source, GPU-capable, multi-language |
| Data models | Pydantic v2 | Type safety, validation, JSON serialisation |
| Config | pydantic-settings | Env var + .env + validation in one |
| CLI | Typer | Rich integration, auto-help, sub-commands |
| API | FastAPI | Async, auto-docs, DI support |
| Logging | Rich + rotating file | Developer-friendly + production log files |
