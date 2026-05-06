# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project: ScoutLens — Football Scouting Intelligence Platform

Full-stack app for tracking players, analyzing match performance, detecting breakout trends, and predicting future value via ML. User builds features incrementally — wait for instructions before adding new feature logic.

## Architecture

- **Frontend** (`frontend/`): Next.js 15 (App Router), Tailwind CSS, Recharts. SSR-enabled. Talks to backend via `NEXT_PUBLIC_API_URL`.
- **Backend** (`backend/`): FastAPI (Python). Serves REST API at `/api/v1`. Handles data processing, aggregation, ML inference.
- **Database**: PostgreSQL 16. Normalized relational schema (13 tables + 1 junction) — models in `backend/app/models/`. Migrations via Alembic (`001` → `002` → `003` → `004` → `005` → `006` → `007`).
- **Cache/Realtime**: Redis 7. Helper functions in `backend/app/core/redis.py`.
- **Queue**: Celery with Redis broker. Worker in `backend/app/tasks/worker.py`. Three queues: `ingestion`, `ml`, `alerts`. Beat scheduler for daily ingestion. Hardened config: time limits (600s hard/540s soft), `acks_late`, `worker_max_tasks_per_child=100`, `prefetch_multiplier=1`.

## Commands

### Full stack (Docker)
```
docker compose up --build        # Start all services (db, redis, backend, celery worker, celery beat, frontend)
docker compose down              # Stop all services
```

### Frontend only
```
cd frontend
npm install
npm run dev                      # http://localhost:3000
npm run build && npm start       # Production build
npm run lint                     # ESLint
```

### Backend only
```
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload    # http://localhost:8000
```

### Database migrations
```
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Celery worker
```
cd backend
celery -A app.tasks.worker worker --loglevel=info -Q ingestion,ml,alerts
```

### Celery beat (scheduled tasks)
```
cd backend
celery -A app.tasks.worker beat --loglevel=info
```

## Key paths

| Purpose | Path |
|---------|------|
| FastAPI entry | `backend/app/main.py` |
| Config/settings | `backend/app/core/config.py` |
| DB session | `backend/app/core/database.py` |
| Redis cache helpers | `backend/app/core/redis.py` |
| Celery config | `backend/app/core/celery_app.py` |
| SQLAlchemy models | `backend/app/models/` |
| Pydantic schemas | `backend/app/schemas/` |
| Shared pagination utility | `backend/app/api/utils.py` |
| API routes | `backend/app/api/routes/` |
| Business logic services | `backend/app/services/` |
| Celery tasks | `backend/app/tasks/` |
| Football-data.org client | `backend/app/services/football_data_client.py` |
| Ingestion orchestration | `backend/app/services/ingestion_service.py` |
| Match stats service | `backend/app/services/match_stats_service.py` |
| Metrics service | `backend/app/services/metrics_service.py` |
| Position baselines | `backend/app/services/position_baselines.py` |
| Alert service | `backend/app/services/alert_service.py` |
| Alert detection tasks | `backend/app/tasks/alerts.py` |
| Player service | `backend/app/services/player_service.py` |
| ML module | `backend/app/ml/` (features.py, models.py, predictor.py, trained_models/) |
| Prediction service | `backend/app/services/prediction_service.py` |
| ML Celery tasks | `backend/app/tasks/ml.py` |
| Metrics Celery tasks | `backend/app/tasks/metrics.py` |
| Aggregated metrics service | `backend/app/services/aggregated_metrics_service.py` |
| Team model | `backend/app/models/team.py` |
| Competition model | `backend/app/models/competition.py` |
| Match model | `backend/app/models/match.py` |
| Aggregated metrics model | `backend/app/models/aggregated_metrics.py` |
| Player dashboard service | `backend/app/services/player_dashboard_service.py` |
| Player dashboard schema | `backend/app/schemas/player_dashboard.py` |
| Dashboard pre-warm tasks | `backend/app/tasks/dashboard.py` |
| Performance indexes migration | `backend/alembic/versions/007_add_performance_indexes.py` |
| Frontend pages | `frontend/src/app/` |
| Reusable components | `frontend/src/components/` |
| API client | `frontend/src/lib/api.ts` |
| TypeScript types | `frontend/src/types/index.ts` |

## Conventions

- Backend routes are registered in `main.py` via `app.include_router(...)` with `settings.API_V1_PREFIX`.
- All DB access goes through SQLAlchemy sessions from `get_db()` dependency.
- Redis cache helpers: `cache_get`, `cache_set`, `cache_delete` in `core/redis.py`.
- Celery tasks route to named queues via `task_routes` in `core/celery_app.py`.
- Frontend uses `@/` path alias for `src/`.
- `useSearchParams()` must be wrapped in `<Suspense>` for Next.js static generation.
- Ingestion stores raw JSON in `raw_api_responses` before processing — never discard raw data.
- `SEASON_SUMMARY` is a sentinel value for `opponent` in `player_match_stats` used by the scorers ingestion to store aggregated season data. Excluded from per-match queries via `opponent != 'SEASON_SUMMARY'` (transitioning to `match_id IS NOT NULL`).
- Table `match_stats` was renamed to `player_match_stats` in migration 005. Code references use `MatchStats` model (tablename `player_match_stats`).
- Each feature follows the pattern: Model → Schema → Service → Route → Frontend component.
- Metrics are computed on-the-fly with Redis caching (key: `metrics:{player_id}:{competition|all}:{date_from|none}:{date_to|none}`, TTL 300s), invalidated on match stat CRUD via wildcard pattern. Standard queries (no date filters) also read from `aggregated_metrics` table as persistent cache.
- `aggregated_metrics` table refreshed via Celery task after ingestion. Period types: "season", "last_5", "last_10". NULL competition_id = all competitions.
- Ingestion dual-writes to both legacy string columns and new FK columns. Teams, competitions, and matches are upserted via `_find_or_create_*` helpers in ingestion_service.
- Query services use FK joins (team_id → teams, match_id → matches → competitions) for filtering, with string-column fallbacks during transition.
- Recharts Tooltip `formatter` must use `(value) => ...` not `(value: number) => ...` to avoid TypeScript errors with `ValueType`.
- Alert detection runs after ingestion via `run_breakout_scan.delay()` chained in ingestion tasks. Also available via `POST /alerts/scan`.
- Alerts use 7-day dedup window: same `(player_id, alert_type)` within 7 days is skipped.
- Recent unread alerts cached in Redis (`alerts:recent`, TTL 600s), invalidated on create/mark-read.
- Dashboard stats (`GET /dashboard/stats`) cached in Redis (TTL 120s), invalidated on alert create/read, match stat CRUD, player track/untrack.
- Tiered cache TTLs: `CACHE_TTL_SHORT` (60s, player lists), `CACHE_TTL` (300s, default), `CACHE_TTL_LONG` (900s, reference data), `CACHE_TTL_DASHBOARD` (120s). Configured in `core/config.py`.
- `invalidate_player_data_caches(player_id)` in `match_stats_service.py` clears summary, trend, competitions, opponents, player_dashboard, and dashboard:stats caches. Called from all match stat CRUD ops.
- Composite player dashboard endpoint: `GET /players/{id}/dashboard` returns player + metrics + summary + trend + competitions + prediction in one cached response. Used by frontend to reduce API calls from 5-8 to 1-2.
- Teams and competitions list endpoints cached with TTL 900s (reference data, rarely changes).
- Predictions list cached with TTL 300s, invalidated on batch prediction runs via `cache_delete_pattern("predictions:list:*")`.
- ML feature engineering reuses `compute_per90`, `compute_rolling_averages`, `compute_form_index` from `metrics_service.py` — sliding window of 5 matches, 43 features total.
- ML models saved via joblib to `backend/app/ml/trained_models/` — not in DB, not in git. Training triggered on-demand via `POST /predictions/train`.
- Performance predictions cached in Redis (key: `prediction:{player_id}`, TTL 3600s), invalidated on batch prediction runs.
- `performance_predictions` table stores ML output (distinct from `value_predictions` which is for market value). `similar_player_ids` stored as JSON string.
- All list endpoints return `{items, total, page, size, pages}` envelope. Pagination params use `Query(ge=1)` validation. Shared `paginate_info()` from `backend/app/api/utils.py`.
- Analytics endpoints have flattened aliases: `/players/{id}/metrics` and `/players/{id}/trend` alongside nested `/players/{id}/matches/metrics` and `/players/{id}/matches/trend`.
- Plural URL convention for resource collections: `/players/{id}/predictions` (not `/prediction`).

## Completed features (12 of N)

### 1. Player Tracking System
CRUD for players + tags. Add/remove/track/untrack players, assign colored tags, filter by position/tracked/search. Many-to-many player↔tag via junction table. Frontend: player list page, add modal, tag manager modal, player detail page.

### 2. Data Ingestion Pipeline
football-data.org API client with sliding-window rate limiter (10 req/min free tier). Ingestion service: `ingest_matches`, `ingest_scorers`, `ingest_team_squad`, `ingest_full_competition`. Celery tasks + Beat schedule (daily). Stores raw JSON + processes into player/match_stats records. Frontend: ingestion panel on dashboard with per-competition triggers + job log viewer. Default competitions: PL, BL1, SA, PD, FL1, CL.

### 3. Match-by-Match Player Tracking
Expanded `match_stats` with 30+ stat columns (xG, xA, passing, defensive, discipline). Service with filtered queries + season aggregation. Frontend: full match history table with 4 stat tabs (Attacking/Passing/Defensive/Discipline), filters (competition/opponent/date/venue), pagination, season summary bar.

### 4. Data Processing & Metrics Engine
On-the-fly computed analytics with Redis caching (TTL 300s). Per-90 normalization (18 stats), rolling averages (last 5 matches), exponential-decay form index (base 0.85, trend detection), position-normalized stats (10 positions, CM fallback). Cache invalidated on match stat CRUD. Frontend: form index badge, per-90 grid, rolling averages card, radar chart on player detail page. Endpoint: `GET /players/{id}/matches/metrics`. Key files: `metrics_service.py`, `position_baselines.py`, `schemas/metrics.py`, `PlayerMetrics.tsx`.

### 5. Player Dashboard
Unified dashboard on player detail page with global filters (competition + date range) propagating to all sections. New `GET /players/{id}/matches/trend` endpoint returns lightweight chronological data for charting. PerformanceChart refactored — 7 toggleable metrics (rating, goals, assists, xG, xA, shots, key passes) with opponent tooltip. Summary and metrics endpoints now accept `date_from`/`date_to`. Metrics cache key expanded to include date range. MatchHistory accepts global filter props (keeps local opponent/venue). New `DashboardFilters.tsx` component. Layout: profile → filters → timeline chart → metrics → match table → ML prediction card.

### 6. Alerts & Breakout Detection System
Rule-based detection engine scanning tracked players after each ingestion (chained via Celery `alerts` queue) or on-demand via `POST /alerts/scan`. Four detection rules: breakout (3+ matches ≥7.5 OR form ≥8.0+rising), form_drop (3+ matches <6.0 OR declining+<5.5), metric_spike (per-90 >2x position baseline), top_form (top 5% form index among tracked players). 7-day dedup window per (player_id, alert_type). Redis-cached recent alerts (`alerts:recent`, TTL 600s). Dashboard wired to live stats (`GET /dashboard/stats`) + recent alerts panel. Alerts page: paginated list, click-to-mark-read, scan button. Key files: `alert_service.py`, `tasks/alerts.py`, `routes/alerts.py`, `schemas/alert.py`.

### 7. Player Rating System (Composite Score)
Position-weighted composite score (0–100) from position-normalized stats. Three categories: Attack (goals, xG, shots_on_target), Creativity (assists, key_passes, dribbles_completed), Defense (tackles, interceptions, clearances, aerial_duels_won). Position weights in `POSITION_WEIGHTS` dict in `position_baselines.py` (same alias resolution + CM fallback). Scaling: 2.0x position avg = 100. Extends `PlayerMetrics` schema with `CompositeRating` (no new endpoint). Frontend: rating card on player detail page (circular badge + 3 progress bars), small badge on player list cards (batch-fetched via `Promise.allSettled`). Key files: `position_baselines.py`, `schemas/metrics.py`, `metrics_service.py`, `PlayerMetrics.tsx`, `PlayerCard.tsx`, `players/page.tsx`.

### 8. Machine Learning Module
XGBoost + Linear Regression for performance prediction (predicted match rating for next 5 matches). KMeans clustering (8 clusters) for similar player discovery. Single global model trained across all players using 43-feature sliding window (5 matches): 18 per-90 + 11 rolling avg + 2 form + 2 trend + 1 xG flag + 10 position one-hot + age. Models saved via joblib to `ml/trained_models/`. New `performance_predictions` table (separate from `value_predictions`). Celery `ml` queue for async training + batch prediction. Predictions cached in Redis (TTL 1hr). Frontend: predictions page with Train/Predict buttons + paginated table. Player detail page: PerformancePredictionCard (rating badge, trend, confidence, similar players). Key files: `ml/features.py`, `ml/models.py`, `ml/predictor.py`, `schemas/prediction.py`, `services/prediction_service.py`, `routes/predictions.py`, `tasks/ml.py`, `PerformancePredictionCard.tsx`.

### 9. API Design (Consistency & Completeness)
Audit and refactor of 30+ endpoints for REST consistency. Shared `paginate_info()` utility in `backend/app/api/utils.py` replaces duplicated implementations. All list endpoints now return `{items, total, page, size, pages}` with `Query(ge=1)` validation. URL changes: `/players/{id}/prediction` → `/players/{id}/predictions` (plural). Aliases: `/players/{id}/metrics` and `/players/{id}/trend` (alongside nested `/matches/` paths). Filtering added: `/predictions` (position, trend, min_confidence), `/alerts` (severity, alert_type, player_id), `/ingestion/logs` (status, job_type). Pagination added to `/players/search`, `/tags` (default size=100), `/ingestion/logs`, `/players/{id}/similar`. Dashboard `avg_prediction_accuracy` wired to real average confidence. Key files: `api/utils.py`, all route files, `player_service.py`, `prediction_service.py`, `alert_service.py`, `ingestion_service.py`, `frontend/src/lib/api.ts`.

### 10. Database Design (Normalization)
Full relational normalization. New tables: `teams`, `competitions`, `matches`, `aggregated_metrics`. Renamed `match_stats` → `player_match_stats`. Added FK columns: `players.team_id` → teams, `player_match_stats.match_id` → matches. Two Alembic migrations: 005 (DDL + table rename) and 006 (data backfill from existing strings). Ingestion dual-writes to old string columns + new FKs. Query services use FK joins with string fallbacks. `aggregated_metrics` serves as persistent cache (season/last_5/last_10 per player per competition), refreshed after ingestion via Celery `ml` queue task. `metrics_service.get_player_metrics()` reads from aggregated table for standard queries, falls back to on-the-fly for custom date ranges. New REST endpoints: `GET /teams`, `GET /teams/{id}`, `GET /competitions`, `GET /competitions/{id}`, `GET /matches`, `GET /matches/{id}`. Frontend: Team/Competition/Match types + API methods. Key files: `models/team.py`, `models/competition.py`, `models/match.py`, `models/aggregated_metrics.py`, `services/aggregated_metrics_service.py`, `tasks/metrics.py`, `schemas/team.py`, `schemas/competition.py`, `schemas/match_schema.py`, `routes/teams.py`, `routes/competitions.py`, `routes/matches.py`. Phase 7 (deferred): drop legacy string columns + remove dual-write code.

### 11. Performance & Scalability
Database performance indexes (migration 007: 5 single-column + 3 composite indexes on hot query paths). N+1 query fixes in prediction_service (batch similar player lookup), match_stats_service (bulk create pre-fetch), aggregated_metrics_service (single fetch + Python grouping), alert_service (batch match stats for all tracked players). Tiered Redis caching: dashboard stats (120s), summaries/trends/predictions (300s), competitions/opponents per player (600s), teams/competitions lists (900s). Centralized `invalidate_player_data_caches(player_id)` in match_stats_service for CRUD operations. Composite `GET /players/{id}/dashboard` endpoint bundles player + metrics + summary + trend + competitions + prediction into one cached response. Celery hardened: time limits (600s/540s), acks_late, max_tasks_per_child=100, prefetch_multiplier=1. New `precompute_dashboards` task warms cache for tracked players after ingestion. Frontend: player detail page uses composite endpoint (2 requests on load, 1 on filter change, down from 5-8). `PlayerMetrics` and `PerformancePredictionCard` accept optional `data` props to skip internal fetches. Key files: `007_add_performance_indexes.py`, `player_dashboard_service.py`, `player_dashboard.py`, `tasks/dashboard.py`, `celery_app.py`.

### 12. UI/UX Requirements
Dark mode via Tailwind v4 `@custom-variant dark` + ThemeProvider context + anti-flash script. ThemeToggle (sun/moon) in Header. All 20+ components updated with `dark:` variants. Chart theming via `chart-theme.ts` utility for Recharts (PerformanceChart + RadarChart). 7 skeleton variants (Skeleton, SkeletonCard, SkeletonTable, SkeletonChart, SkeletonMetrics, SkeletonProfile, SkeletonStatsGrid) replacing all "Loading..." text. Responsive sidebar via AppShell component (mobile overlay + hamburger, desktop always-visible). Toast notification system via ToastProvider (success/error/info, auto-dismiss 3s). URL-persisted filters on players page (position, tracked, search, page) and player detail page (competition, date range) via `useSearchParams()` + `router.replace()`. Dynamic notification badge in Header (unread alert count). Real Alert Overview chart on dashboard. Key files: `ThemeProvider.tsx`, `ThemeToggle.tsx`, `chart-theme.ts`, `Skeleton.tsx`, `AppShell.tsx`, `Toast.tsx`, `globals.css`.

## Pending features (user will specify one at a time)

- **ML Value Prediction** — `value_predictions` table exists with market value columns. Can be trained separately from performance prediction. `ValuePredictionChart` component exists but isn't wired to real data.
- **Advanced Stats Ingestion** — SofaScore scraping or paid APIs for detailed xG/xA per match (currently null from free API).

## Decisions made

- Using football-data.org free tier as primary data source; will migrate to paid APIs later.
- Raw API responses are always stored before processing for audit/reprocessing.
- Free API doesn't provide per-player minutes or xG/xA — those fields exist in the schema for future paid API or manual entry.
- Ingestion creates per-player match records for all players in our DB whose `current_club` matches a team in the match (not just tracked players).
- `match_stats.external_match_id` used for deduplication during ingestion.
- Metrics computed on-the-fly with Redis caching (not a new DB table) — dataset per player is small (~30-50 matches/season).
- Exponential decay form index (base 0.85) — gives recent matches more weight while considering a 5-match window.
- Position baselines as static Python dict — 10 positions are fixed domain knowledge, not user-editable.
- Dedicated `/matches/trend` endpoint for charts — lightweight chronological data without pagination overhead.
- Dashboard global filters (competition + date) at page level; match table keeps local opponent/venue filters.
- Alert scan triggered after ingestion (not on a timer) — alerts are meaningful only with new data. Reuses `compute_form_index`, `compute_per90`, `compute_position_normalized` directly from metrics_service.
- No authentication system yet — admin operations are open.
- Composite rating extends PlayerMetrics (no separate endpoint) — computed alongside existing metrics, cached together, backward-compatible via default `CompositeRating()`.
- Position weights co-located with baselines in `position_baselines.py` — same alias resolution + CM fallback.
- Composite score scaling: 2.0x position average = 100 (capped). Category scores capped at 3.0x before weighting.
- Player list batch-fetches ratings via `Promise.allSettled` — passes to PlayerCard as prop to avoid N+1 API calls in child components.
- `performance_predictions` table separate from `value_predictions` — different domain (match rating vs. market value). Existing value_predictions kept for future market value ML.
- Single global ML model (not per-player) — individual players have ~10-25 sliding window samples, not enough for per-player models. Position one-hot + age handle position-specific patterns.
- ML training is on-demand (not automatic after ingestion) — training is expensive and not meaningful on every small data update.
- Models saved via joblib to filesystem, not DB — binary blobs don't belong in PostgreSQL. `*.joblib` excluded from git.
- Prediction cache TTL 1 hour (vs 5 min for metrics) — predictions only change on retrain or new batch run.
- Minimum 10 matches with valid ratings for ML eligibility.
- Shared `paginate_info()` in `api/utils.py` — single source of truth for pagination math, replaces duplicated implementations.
- Tags default `size=100` on pagination — keeps existing dropdowns working without code changes (tags list is typically <20).
- Flattened URL aliases (not renames) — original nested `/matches/metrics` paths kept for backward compatibility.
- Dashboard `avg_prediction_accuracy` wired to real `AVG(confidence)` from performance_predictions table.
- Dual-write during normalization transition — new FK columns alongside old string columns. Legacy columns dropped only in Phase 7.
- `aggregated_metrics` as persistent cache, not full replacement — standard queries read from table, custom date ranges computed on-the-fly. Refreshed after ingestion via Celery.
- Team dedup by unique `name` constraint. Spelling variations are a data quality issue handled separately.
- Table renamed `match_stats` → `player_match_stats` to clarify per-player-per-match nature.
- `SEASON_SUMMARY` rows get `match_id = NULL` during backfill. Queries transition from string check to `match_id IS NOT NULL`.
- Match home/away resolution during backfill uses `match_stats.venue` + `player.team_id`.
- Aggregated metrics refresh chained after ingestion alongside alert scan and dashboard pre-warm — all run as independent Celery tasks.
- `metrics_service` transparently reads from aggregated table first, falls back to on-the-fly — API consumers see no change.
- Backward-compatible API: new FK fields (`team_id`, `team_name`, `match_id`) added alongside existing string fields.
- `performance_predictions` and `value_predictions` remain separate tables — different schemas and ML pipelines.
- Tiered cache TTLs balance freshness with DB load: 60s (player lists), 120s (dashboard), 300s (metrics/summaries), 600s (per-player reference), 900s (teams/competitions), 3600s (predictions).
- Composite dashboard endpoint bundles all player data — reduces frontend from 5-8 to 2 API calls on load and 1 on filter change.
- `invalidate_player_data_caches()` centralized in match_stats_service — clears summary, trend, competitions, opponents, player_dashboard, and dashboard:stats caches from all CRUD ops.
- N+1 fixes use Python-side grouping with `defaultdict` — single batch query then group, avoids complexity of complex SQL JOINs.
- Composite indexes use raw SQL in Alembic (`op.execute(text(...))`) since `op.create_index` doesn't support DESC column ordering.
- Celery hardened: time limits, acks_late, max_tasks_per_child, prefetch_multiplier. Prevents runaway tasks and memory leaks.
- Dashboard pre-warm task chained after ingestion alongside alert scan and metrics refresh — warms Redis cache for all tracked players.
- Frontend components accept optional `data` props — skip internal fetch when parent provides data via composite endpoint. MatchHistory keeps its own fetch (independent pagination).
- Predictions list cache invalidated on batch prediction only (not on training alone) — predictions must be re-run to reflect new model.
