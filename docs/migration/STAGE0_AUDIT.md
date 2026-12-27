# Stage 0 — Read-Only Architecture Audit (GIMAO → Java 21 / Spring Boot 3 / MySQL 8 / React + TS / Spring AI + RAG)

Audit date: 2026-12-26
Working tree audited: `~/Projects/GIMAO` (customized SmartHospital/GIMAO).
Original extracted ZIP (untouched): `~/Downloads/GIMAO-main`.
No source files, containers, databases or records were modified during Stage 0.

## 1. Current technology stack

| Layer | Current implementation |
|---|---|
| Backend | Python 3.9, Django 4.2, Django REST Framework, django-filter, drf-yasg, django-crontab, Gunicorn |
| Database | MariaDB 10.6 (MySQL-compatible dialect; `django.db.backends.mysql`, `utf8mb4`, `STRICT_TRANS_TABLES`) |
| Frontend | Vue 3 + Vuetify 3 + Vuex + Vue Router 4 + ApexCharts + vue-cal, built with Vue CLI 5 (webpack) |
| Web server | Nginx (reverse proxy `/api`, `/media`, `/static`, SPA fallback), WhiteNoise on Render |
| Auth | Custom `ApiTokenMiddleware`: `Authorization: Bearer <token>`, SHA-256 hash stored in `security_apitoken`, 24 h validity, revocable; BCrypt-like Django `make_password` for `Utilisateur.motDePasse` |
| Files | Local filesystem `MEDIA_ROOT` (`backend/media/`, `documents/`, `equipement_images/`, `images/`) |
| Tests | pytest + pytest-django (SQLite in-memory), Vitest + Testing Library (jsdom) |
| Tooling | Docker Compose, Render Blueprint (`render.yaml`) |

## 2. Codebase inventory (measured)

- **115** Python source files (excluding migrations/tests), **34** Django migrations.
- **45** custom Django models across 7 apps: `utilisateur` (7), `donnees` (6), `stock` (5), `equipement` (8), `maintenance` (10), `security` (1), `smart_hospital` (8).
- **57** live database tables (45 custom + 12 Django/DRF/auth internals).
- **~170** unique `/api/` URL patterns (487 raw URL patterns including DRF format suffixes and Django admin).
- **64** frontend routes, **136** Vue SFCs, **45** JS modules.
- **148** permission codes in 18 modules, **5** roles, **235** role-permission links.
- **25** pytest spec files, **23** Vitest spec files.
- **CI/docs**: `README.md`, `AUTHORS`, `LICENSE` (AGPL-3.0), `GUIDE_INSTALLATION.md`, `docs/SMART_HOSPITAL.md`, `docs/RENDER_DEPLOYMENT.md`, `render.yaml`.

## 3. Live database state (read-only row counts)

| Table group | Rows |
|---|---|
| `gimao_log` | 973 |
| `gimao_lieu` | 3 |
| `gimao_role` / `gimao_permission` / `gimao_role_permission` / `gimao_module` | 5 / 148 / 235 / 18 |
| `gimao_type_document` / `gimao_type_plan_maintenance` | 12 / 3 |
| `gimao_utilisateur` / `auth_user` / `security_apitoken` | 2 / 1 / 22 |
| `gimao_sh_assistant_conversation` / `gimao_sh_assistant_message` | 5 / 6 |
| All equipment, DI/BT, counters, plans, inventory, QR/prediction tables | 0 |

This is a fresh local database with reference data, two user accounts (`responsable`, `Unnati811`), audit history and a few AI conversations — **no operational equipment or work-order records**. Migration of a populated production database will require re-running the same export/import/verification procedure with real counts.

## 4. Functional modules discovered

1. **Auth & users:** registration (`/register`, Operator role only), login, exists, first-login password setup, password change, logout/token revocation, user CRUD, enable/disable, custom permissions, technician listing, 5 seeded roles, 148 granular `module:action` permissions, `Module` catalog.
2. **Reference data:** locations hierarchy (`Lieu`, tree/parents/children), manufacturers, suppliers, addresses, document types, equipment models, equipment families, documents (upload/download).
3. **Equipment:** CRUD, status history (`StatutEquipement`), counters (`Compteur`), triggers/thresholds (`Declencher`), composition (`Constituer`), documents (`DocumentEquipement`), archive, KPI (MTBF/MTTR/failure count), status history endpoint, bulk Excel import + template, Excel export.
4. **Maintenance requests (DI):** CRUD, accept/refuse/transform-to-work-order, status update, document attach/delink, archive, filters (`par_equipement`, `par_utilisateur`, `en_attente`, `traitees`), QR breakdown reporting with severity/priority/photo attachments.
5. **Work orders (BT):** CRUD, create-with-DI, technician assignment, status transitions (`EN_ATTENTE → EN_COURS → TERMINE → CLOTURE`, `EN_RETARD`), closure approval/refusal, spare-parts consumption/reservations/distribution (`BonTravailConsommable`, `...Reservation`), recovered-parts flow, documents, calendar, assigned-to, stock list.
6. **Preventive maintenance:** `PlanMaintenance`, type catalog, plan consumables/documents, `forcer_calcul`, `par_equipement`, calendar endpoint; cron jobs `update_bt_status`, `update_counter`, `update_calendar_counters`, `delete_useless_tokens`.
7. **Inventory:** consumables, warehouses (`Magasin`), stock levels (`Stocker`), supplier/price records (`PorterSur`), model compatibility (`EstCompatible`), stock transfer, archive, low-stock/out-of-stock views.
8. **Dashboard & analytics:** permission-scoped KPI stats (`/api/stats/`), SmartHospital risk overview/trends/department distribution, recent DI/BT, alerts, AI insight card.
9. **Reports & exports:** 19 export permission scopes (`api/export/`, `api/export/fields/`), Excel import/export via openpyxl.
10. **Audit:** `gimao_log` via Django signals (create/update/delete diffs) + `gimao_sh_audit` for QR/AI/prediction operations, read-only `/api/logs/`.
11. **SmartHospital / QR:** opaque QR tokens (`gimao_sh_equipment_qr_token`), SVG + PNG + printable labels, camera/manual/ID lookup, full equipment profile & timeline, quick fault reporting, calibration records & reminders.
12. **SmartHospital / AI Assistant:** conversations/messages, permission-scoped context, retrieval over uploaded documents (`DocumentIndex`), citations, offline deterministic fallback, Groq-compatible provider via env, rate limiting, safety guard.
13. **SmartHospital / Predictive:** `statistical-risk-v1.0` modular risk engine, 148→? snapshots, confidence, factors, recommendations, department aggregation, model evaluation hook, engineer acknowledgement, explicit recommendation→plan/request conversion, cron `run_scheduled_tasks`.

## 5. Authentication & authorization specifics to preserve

- Tokens are **opaque random strings** stored only as SHA-256 hashes (`security_apitoken.token_hash`), 24 h TTL, revocable (`is_revoked`). JWT migration must preserve login/logout semantics and 24 h expiry via short-lived signed JWT + refresh/revocation strategy (e.g. token version or deny-list).
- `Utilisateur` is a custom model (not Django `auth.User`), keyed by `nomUtilisateur` + unique `email`, with `motDePasse` nullable (first-login password setup). `auth_user` holds only the Django Admin superuser.
- Permission strings are `<module>:<action>` (148 codes); effective permissions = custom `UtilisateurPermission` overrides if present, otherwise `RolePermission`. **Backend enforcement exists only in `smart_hospital` endpoints; core endpoints rely on frontend guards.** Spring Security must enforce permissions server-side on *all* legacy-compatible endpoints while keeping the frontend nav behaviour.
- Some French **DB data values** are used as code comparisons and must be preserved verbatim during migration: role names (`Responsable GMAO`, `Technicien prod`, `Technicien maintenance`, `Magasinier`, `Opérateur prod`), status/type codes (`EN_ATTENTE`, `ACCEPTEE`, `REFUSEE`, `TRANSFORMEE`, `EN_COURS`, `TERMINE`, `EN_RETARD`, `CLOTURE`, `EN_FONCTIONNEMENT`, `DEGRADE`, `A_LARRET`, `HORS_SERVICE`, `CORRECTIF`, `PREVENTIF`, `Calendaire`, `Numérique`, `Préventive conditionnelle`, `Préventive systématique`), location types, permission codes and log `type` values (`création`, `modification`, `suppression`).

## 6. Local toolchain readiness (Stage 1 feasibility)

- Java **23.0.2** and Maven **3.9.16** installed; Node **26.10.0**, Docker **29.10.2**, `mysql` client + `mysqld` available; 77 GiB free disk.
- **JDK 21 is not installed locally**; Spring Boot 3.x can be built targeting Java 21 via Maven toolchain/Docker (`eclipse-temurin:21-jdk`) or by installing JDK 21 with approval. This is not a Stage 0 blocker.

## 7. Stage 0 identified risks

1. **Feature parity scope is large:** ~170 API endpoints, 45 entities, 64 frontend routes, 148 permissions, Excel import/export, 4+ cron jobs, 3 SmartHospital AI/QR/prediction modules.
2. **Backend permission gap:** legacy Django endpoints do not enforce `module:action` server-side; moving to Spring Security will tighten enforcement, which can break clients relying on unguarded calls unless mapped carefully.
3. **MariaDB → MySQL 8 differences:** `JSONField` (Django stores JSON text), `DATETIME(6)` precision, `utf8mb4` collations, `STRICT_TRANS_TABLES`, MyISAM/InnoDB engine differences, `ON DELETE` cascade behaviour, index name length (64 chars), `Zero Date` handling.
4. **Password hash migration:** Django PBKDF2 vs Spring Security BCrypt — cannot transparently verify existing hashes; requires dual-verification (PBKDF2 fallback on first login + rehash to BCrypt) or controlled password reset for the 2 existing accounts.
5. **File storage:** local `MEDIA_ROOT` files must be migrated to a shared volume/object storage; DB `cheminAcces` paths must be preserved or rewritten consistently.
6. **RAG/Qdrant/LLM costs:** Qdrant and embedding/LLM providers are new services. Free/local options exist (e.g. Ollama embeddings/LLM or provider-free deterministic retrieval fallback), but no paid service should be enabled without approval.
7. **CamelCase DB columns:** GIMAO uses mixed camelCase/snake_case table and column names; JPA entity mapping must use explicit `@Table`/`@Column` names to avoid a destructive schema rename.
8. **Known legacy defects to preserve or fix explicitly:** `DemandeIntervention.en_attente`/`traitees` reference a nonexistent `date_traitement`; `delink_document` calls `.remove()` on through M2M; `test_counter_cron` 4 failures; 6 seeded-permission test collisions. These must be documented rather than silently dropped.

## 8. Stage 0 conclusion

The existing application is fully mapped at model, table, API, permission and route level. **No implementation or database operation has begun.** Proceed to Stage 1 only after the migration strategy and feature-parity matrix (`FEATURE_PARITY_MATRIX.md`, `MIGRATION_STRATEGY.md`) are reviewed and approved.
