# Industrial AI Datasheet Intelligence & Recommendation System

## Architecture Plan — Iteration 1

> **Status:** Planning  
> **Repo:** `Agentic_Aut0mator`  
> **Last updated:** 2026-05-15

---

## Overview

An AI-assisted engineering knowledge system that automatically ingests technical datasheets from PDFs and dealer websites, extracts structured specifications, computes engineering parameters, and provides intelligent product recommendations through a conversational interface.

**Core problem:** Industrial product datasheets are semi-structured, inconsistent, and expensive to process manually. Engineers currently spend significant effort reading PDFs, extracting specifications, normalizing values, and comparing products. This system reduces that manual effort through an automated + human-verified pipeline.

---

## System layers

The platform is divided into nine concern layers, each independently deployable. No layer has direct knowledge of its neighbors — all communication happens through defined interfaces (queues or REST contracts).


![Master architecture overview](/docs/images/master_overview.png)



| Layer                | Service name       | Responsibility                                                                  |
| -------------------- | ------------------ | ------------------------------------------------------------------------------- |
| P1 — Ingestion       | `svc_ingestion`    | Fetch PDFs, scrape vendor sites, OCR, extract tables, store raw docs            |
| P2 — Extraction      | `svc_processing`   | Parse parameters, identify products, extract units, output semi-structured JSON |
| P3 — Normalization   | `svc_processing`   | Normalize units, map to canonical schema, score confidence, detect anomalies    |
| P4 — HITL validation | `svc_hitl`         | Human review dashboard, correction editor, approval workflow                    |
| P5 — Storage         | `svc_storage`      | Structured DB, vector DB, search index, knowledge base                          |
| P6 — Calc engine     | `svc_intelligence` | FoV, depth, compatibility calculations; constraint validation                   |
| P7 — Recommendation  | `svc_intelligence` | Product ranking, trade-off comparison, explainability                           |
| P8 — RAG assistant   | `svc_rag`          | Natural language querying, hybrid retrieval, grounded answers                   |
| P9 — Agents          | `svc_agents`       | Future: multi-step reasoning, self-correction, tool-calling (not yet built)     |

---

## Execution flow

The runtime execution path from raw document to engineer-facing answer:


![Execution flow](/docs/images/execution_flow.png)


```
Raw PDF / website
  → svc_ingestion    (OCR, table extract, raw store)
  → [queue]
  → svc_processing   (extract → normalize → score)
  → [queue]
  → svc_hitl         (human review → approve / correct)
  → svc_storage      (verified write → Postgres + vector DB + search index)
  → svc_intelligence (calc engine + product matcher)
  → svc_rag          (retrieval + LLM context + chat UI)
  → Engineer
```

Async queues sit between ingestion→processing and processing→HITL. Everything downstream of storage is synchronous (on-demand query).

---

## Ingestion pipeline



**Input sources:** PDFs, dealer websites, product specification pages, scanned documents.

**Technologies:**

| Component        | Tech                                |
| ---------------- | ----------------------------------- |
| PDF parsing      | Docling                             |
| Table extraction | Camelot                             |
| OCR              | Tesseract / cloud OCR               |
| Web scraping     | BeautifulSoup, Playwright, Selenium |
| Raw storage      | S3-compatible store + metadata DB   |

**Outputs:** raw text, tables (JSON), images, source metadata, source references.

**Challenges:**

- OCR noise on scanned datasheets
- Broken / multi-page tables
- Vendor-inconsistent layouts
- Embedded images that contain spec data

---

## Extraction pipeline

Converts unstructured/semi-structured datasheets into machine-readable structured data.

**Extraction targets:** product names, technical parameters, units, descriptions, application notes.

**Known inconsistencies to handle:**

|Vendor variant|Canonical field|
|---|---|
|FoV, Field of View, FOV|`field_of_view_deg`|
|FPS, Frame Rate, Frames/s|`frame_rate_fps`|
|Pixel Size, Sensor Pixel Size, Pixel Pitch|`pixel_size_um`|

**Output:** semi-structured JSON per product, with per-field confidence scores.

---

## Normalization

Standardizes extracted information into a unified schema before storage.

- Unit conversion: `inches ↔ mm`, `μm ↔ mm`, `fps ↔ Hz`
- Terminology standardization across vendors
- Duplicate / conflict resolution
- Anomaly detection (values outside physically plausible ranges)
- Confidence scoring: `high / low / flagged`

**Output:** canonical structured records ready for HITL review.

---

## HITL validation lifecycle
<<<<<<< HEAD
![validation_cycle](/docs/images/service_boundaires.png)
Human-in-the-loop review ensures data quality before any record enters permanent storage. High-confidence records may auto-approve; low-confidence or flagged records always go to human review.

```
AI extraction
  → confidence scoring
  → [high confidence?] → auto-approve → storage
  → [low / flagged]   → human review dashboard
                            → accept  → storage
                            → correct → correction editor → re-score → storage
                                  ↑
                        (corrections feed back as extraction training signal)
```

**Dashboard requirements:**

- Side-by-side: original PDF / source page + extracted fields
- Highlight low-confidence values
- Inline edit with diff tracking
- Accept / reject per field or per product
- Full audit log — every edit is versioned, source-linked, reviewer-attributed

**Trigger for extraction retraining:** if human correction rate exceeds 30% of fields, the extraction model needs retuning.

---

## Knowledge storage layer

|Store|Technology|What lives here|
|---|---|---|
|Structured DB|PostgreSQL|Product specs, parameters, vendor info, source refs|
|Vector DB|pgvector or Weaviate|Embeddings for semantic search|
|Search index|Elasticsearch|Full-text and faceted search|
|Knowledge base|Document store|Original PDFs, extracted tables, use-case descriptions|

All stores sit behind the `svc_storage` interface — no upstream service queries them directly.

---

## Engineering calculation engine

Domain-specific calculations on verified data:

|Function|Inputs|Output|
|---|---|---|
|FoV calculation|sensor size, focal length, distance|`field_of_view_deg`|
|Depth of view|aperture, pixel size, distance|`depth_of_view_mm`|
|Compatibility check|user constraints vs product params|pass / fail / marginal|
|Candidate filtering|all constraints combined|ranked candidate set|

**Caching:** results for a given (product, constraint) pair are deterministic — cache aggressively. Invalidate only when a product record is corrected.

---

## Product recommendation engine

Takes a filtered candidate set from the calc engine and produces ranked, explainable recommendations.

**Inputs:** user constraints — required FoV, conveyor speed, lighting conditions, resolution, pixel size.

**Outputs:**

- Top N ranked products with scores
- Trade-off comparison across alternatives
- Natural language explanation of why each product was recommended or excluded

---

## RAG / AI assistant

Conversational interface for engineering queries.

**Example queries:**

- "Find cameras suitable for conveyor inspection at 2 m/s"
- "Which products support FoV > 120°?"
- "What is the pixel size of the Basler acA2500?"

**Architecture:** NL query parser → hybrid retrieval (vector + keyword) → context builder → LLM → grounded answer with source citations.

**Caching:** repeated queries on the same product category can be cached at the retrieval layer.

---

## Future: agentic layer

Not built in iteration 1. Planned as an opt-in extension once RAG is stable.

|Agent|Capability|
|---|---|
|Planner agent|Multi-step engineering workflows|
|Tool-caller|Invokes calc engine, retrieval, external APIs|
|Self-correction|Detects missing parameters, re-triggers extraction|
|Clarification agent|Asks follow-up questions to resolve ambiguous requirements|

`svc_agents` sits on top of all other services and calls them as tools. No other service depends on it — safely deferred to a later milestone.

---

## Service boundary map

Each service is independently deployable. Communication is always through an explicit interface.


|Service|Interface type|Scales by|
|---|---|---|
|`svc_ingestion`|Async job queue|Add workers|
|`svc_processing`|Async job queue|Add workers (stateless)|
|`svc_hitl`|REST API + WebSocket|Low traffic — single instance to start|
|`svc_storage`|Internal REST / ORM|DB replicas, read replicas|
|`svc_intelligence`|Synchronous REST|Horizontal, stateless|
|`svc_rag`|Synchronous REST|Horizontal, scale with usage|
|`svc_agents`|Orchestration layer|Independent, future|

---

## Build order

Phases are sequenced so each milestone is usable on its own before the next begins.

**Milestone 1 — Data foundation** `svc_ingestion` → `svc_processing` → `svc_storage` Prioritize getting 50–100 products into the structured DB. Nothing else works without verified data.

**Milestone 2 — Human verification** `svc_hitl` Start HITL immediately so humans can review data as it arrives. Do not wait for a large batch.

**Milestone 3 — Intelligence + conversational interface** `svc_intelligence` + `svc_rag` Build once the corpus is large enough (50–100 verified products minimum) to make recommendations meaningful.

**Milestone 4 — Agentic extension** `svc_agents` Only after RAG is stable and the calc engine has been validated on real engineering queries.

---

## Queue strategy

|Queue position|Why async?|Suggested tech|
|---|---|---|
|Ingestion → processing|PDF jobs are slow (OCR can take 30–60 s per doc)|Redis Streams / Celery|
|Processing → HITL|Batch reviews are more efficient than real-time|Redis Streams / Celery|
|Scale trigger|> 1000 documents/day|Migrate to Kafka|

---

## Observability checkpoints

|Point|What to watch|Why|
|---|---|---|
|Ingestion|Failure rate, OCR confidence distribution|OCR quality drops silently on certain scan types|
|Processing|Per-field extraction success rate|Catch vendor format changes early|
|Normalization|Anomaly flag rate|Rising flags = schema drift|
|HITL|Correction rate per field|> 30% → extraction needs retraining|
|RAG|Retrieval hit rate, answer latency|Degradation correlates with corpus quality|

---

## Tech stack summary

|Layer|Primary tech|
|---|---|
|PDF ingestion|Docling, Camelot, Tesseract|
|Web scraping|Playwright, BeautifulSoup|
|Extraction / NLP|LLM (OpenAI / local) + regex rules|
|Unit normalization|pint|
|Task queue|Celery + Redis|
|Structured DB|PostgreSQL|
|Vector DB|pgvector (start), Weaviate (scale)|
|Search|Elasticsearch|
|Calc engine|Python — NumPy + custom domain logic|
|RAG|LangChain or LlamaIndex|
|API layer|FastAPI|
|HITL UI|React + FastAPI|
|Observability|Prometheus + Grafana|

---

## Open questions for iteration 2

- Which LLM for extraction — hosted API or local model (Ollama)?
- Embedding model selection for the vector DB
- HITL user role model — single reviewer or multi-level approval?
- Data retention and source licensing for scraped vendor content
<<<<<<< HEAD
- Authentication strategy for the RAG chat interface
=======
- Authentication strategy for the RAG chat interface
>>>>>>> 271983d (Remove unnecessary files)
