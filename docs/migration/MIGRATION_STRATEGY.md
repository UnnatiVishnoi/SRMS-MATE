# Migration Strategy — GIMAO → Java 21 / Spring Boot 3 / MySQL 8 / React TS / Spring AI + RAG

## Guiding principle
**Isolate first, never overwrite.** The Python/Django/Vue/MariaDB implementation and its live
database remain untouched throughout migration. The new stack is built in a separate directory
(`~/Projects/SmartHospitalJava/` or a `java-migration/` subtree of this repo — to be confirmed),
with its **own MySQL 8 instance on a separate port/volume**. Cutover happens only after
record-count, foreign-key, integrity and feature-parity verification and explicit approval.

## Stage plan and gates

| Stage | Scope | Exit gate |
|---|---|---|
| 0 | Read-only audit, feature-parity matrix, strategy (this document set) | Audit accepted; approval to create isolated target project |
| 1 | Target structure: Maven multi-module or single modular monolith (`com.smarthospital.{auth,users,roles,departments,equipment,maintenance,workorders,preventive,inventory,suppliers,notifications,reports,audit,analytics,ai,rag}`), React+TS+Vite+Tailwind skeleton, Docker Compose for MySQL 8 + Qdrant (isolated ports) | `mvn -q compile` and `npm run build` pass; no original files changed |
| 2 | Flyway `V1__baseline_mysql8.sql` generated from the audited 45 custom entities, explicit `@Table`/`@Column` names preserving camelCase, FKs, indexes, unique constraints. Safe migration pipeline: **backup → schema create → export → transform → import → count comparison → FK validation → integrity report** | `flyway migrate` on clean MySQL 8 + automated migration verification test passes; original MariaDB byte-for-byte unchanged |
| 3 | Core backend: Spring Security JWT + BCrypt/PBKDF2 fallback, users/roles/permissions, equipment & reference data, DI, BT, preventive, inventory, reports, audit, cron | Integration tests (Testcontainers MySQL 8) pass for login/permissions and core CRUD workflows |
| 4 | React + TypeScript frontend: all required pages, role-based nav, loading/empty/error states, charts, forms, API client | `npm run build`, component/API/auth workflow tests pass |
| 5 | QR (ZXing PNG/labels/scan/timeline/fault reporting), Document Management, **RAG** (Spring AI ingestion → chunk → embed → Qdrant → semantic search → grounded answer with page citations), Predictive risk engine | RAG ingestion + retrieval + citation grounding tests pass with real uploaded test documents; no fabricated answers |
| 6 | Feature-parity audit, DB integrity, regression/security checks, frontend prod build, Docker verification | Parity matrix all `MIGRATED + VERIFIED`; vulnerability/secret scan clean |
| 7 | Documentation: architecture, ER schema, OpenAPI, local dev, deployment, migration report | Docs complete and reviewed |

## Database migration procedure (MariaDB 10.6 → MySQL 8.0)

1. **Backup (non-destructive):** `mysqldump --single-transaction --routines --triggers --set-gtid-purged=OFF` from the original MariaDB into a timestamped backup file; record SHA-256 checksum. Never modify the source instance.
2. **Schema mapping:**
   - Keep existing `db_table` and column names (including camelCase) via explicit JPA `@Table`/`@Column` annotations — no destructive rename of historical tables.
   - Map Django `AutoField`/`BigAutoField` → `BIGINT AUTO_INCREMENT` (preserve IDs).
   - Map `CharField(n)` → `VARCHAR(n)`, `TextField` → `TEXT`/`LONGTEXT`, `DateTimeField` → `DATETIME(6)`, `DateField` → `DATE`, `DecimalField` → `DECIMAL(p,s)`, `BooleanField` → `TINYINT(1)`, `JSONField` → `JSON` (MySQL 8 native), `FileField` → `VARCHAR(255)` path.
   - Preserve `utf8mb4_unicode_ci` (or normalize to `utf8mb4_0900_ai_ci` with a verified collation test), `STRICT_TRANS_TABLES`, FK `ON DELETE` behaviour matching Django (`CASCADE`, `PROTECT` → `RESTRICT`, `SET_NULL`).
   - Recreate indexes using the names embedded in Django migrations (<= 64 chars in MySQL 8).
3. **Data export/import:** generate deterministic INSERT scripts (or CSV per table) ordered by FK dependencies; disable FK checks only *inside the isolated target import transaction*, re-enable and validate afterwards. Normalize Django boolean `0/1`, `NULL` handling and JSON text.
4. **Verification (automated, reported):**
   - Per-table row-count comparison source vs target (exact match).
   - FK integrity query across all foreign keys (0 orphans).
   - Unique constraint and NOT NULL validation.
   - Checksum sampling of audit log, roles/permissions, user accounts and document paths.
   - Flyway `info`/`validate` clean and baseline checksum recorded.
   - Write `docs/migration/MIGRATION_REPORT.md` with actual numbers only after running against real data.
5. **Media files:** copy `backend/media/` to the new persistent volume and verify every `cheminAcces`/`lienImage`/`photoProfil` path resolves.

## Authentication & permission migration

- Migrate `gimao_utilisateur` (custom user; nullable password) and `security_apitoken` (SHA-256 hash of opaque token) into JPA entities.
- **Password compatibility:** Django uses PBKDF2-SHA256 (`pbkdf2_sha256$iterations$salt$hash`). Spring Security's `DelegatingPasswordEncoder` will register a `PBKDF2PasswordEncoder` verifier alongside BCrypt; on successful legacy login, transparently re-hash to BCrypt. Accounts without a password keep the first-login `/set-password` flow.
- **JWT:** short-lived signed access token (e.g. 15–60 min) + refresh token with server-side revocation/token_version to preserve logout invalidation; secrets injected via environment variables only.
- **Permissions:** import all 148 `module:action` codes, 18 modules, 5 roles, 235 role links and per-user overrides. Enforce with `@PreAuthorize("hasAuthority('eq:viewList')")` (or equivalent evaluator) on **every** endpoint, closing the legacy backend enforcement gap; update frontend guards accordingly.

## RAG architecture (Spring AI)

- **Ingestion:** upload endpoint (`POST /api/v1/rag/documents`) accepts PDF/TXT/MD; `TikaDocumentReader`/`PdfDocumentReader` → `TokenTextSplitter` (chunk ~800 tokens, 150 overlap) → metadata `{documentId, equipmentId, departmentId, filename, page}` → embedding model → Qdrant collection.
- **Retrieval:** Spring AI `VectorStore.similaritySearch(SearchRequest)` with metadata filters for user permissions, equipment/department scope; top-K grounded chunks with page numbers.
- **Generation:** system prompt enforcing "answer only from retrieved context; cite `[document:page]`; state when information is unavailable; no patient diagnosis or autonomous safety approval". Provider abstraction allows OpenAI-compatible, Groq, or local Ollama; **deterministic retrieval-only fallback** when no LLM key is configured. Never send entire database to a provider.
- **Verification:** fixture documents with known text and page numbers; assert ingestion creates chunks with embeddings in Qdrant, retrieval returns the right chunk under metadata filters, answers cite the right document/page, and out-of-scope/unanswerable questions return an honest "not found" response.

## QR & Predictive migration

- QR tokens: migrate `gimao_sh_equipment_qr_token` verbatim so printed labels continue to resolve; ZXing generates PNG/SVG; keep `sh:qr.view` (manage) vs `sh:qr.scan` + `di:create` (scan/report) permission split.
- `QRBreakdownReport` metadata (severity/priority) maps to a dedicated table linked to `maintenance_request_id`.
- Predictive: migrate `gimao_sh_prediction_snapshot` (including `risk_category`, `contributing_factors`, `recommendations`, `confidence`, `model_version`); Java `RiskModel` interface with `StatisticalRiskModel(version=statistical-risk-v1.0)` reproducing the transparent weighted formula; optional Python FastAPI adapter behind an interface only when labelled data exists; snapshot history and engineer acknowledgement preserved.

## Cost & approval gates
- **No paid services without approval:** Qdrant runs locally/self-hosted via Docker; LLM provider key optional; PostgreSQL/Render not required for this migration.
- **Explicit approvals needed before execution:** (1) target directory choice, (2) JDK 21 installation or Docker-based JDK 21 build, (3) creation of isolated MySQL 8 + Qdrant containers and migration of real database backup.

## Stage 0 status
Audit and strategy documented. **Implementation has NOT started; no database backup, export, import or schema change has been executed.**
