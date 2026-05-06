# ScoutLens — Football Scouting Intelligence Platform

Full-stack platform for scouts, football clubs, and sports journalists to track players, analyze match-by-match performance, detect breakout trends, and predict future player value using machine learning.

## System Architecture

```
┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│   Frontend   │────▶│   Backend   │────▶│  PostgreSQL   │
│  Next.js 15  │     │   FastAPI   │     │    16-alpine  │
│  port :3000  │     │  port :8000 │     │  port :5432   │
└─────────────┘     └──────┬──────┘     └──────────────┘
                           │
                    ┌──────┴──────┐
                    │    Redis    │
                    │  7-alpine   │
                    │  port :6379 │
                    └──────┬──────┘
                           │
              ┌────────────┴────────────┐
              │                         │
        ┌─────┴─────┐           ┌──────┴──────┐
        │  Celery    │           │  Celery     │
        │  Worker    │           │  Beat       │
        │  (3 queues)│           │  (scheduler)│
        └────────────┘           └─────────────┘
```

- **Frontend:** Next.js 16 (App Router), Tailwind CSS v4, Recharts, dark mode
- **Backend:** FastAPI (Python), SQLAlchemy ORM, Pydantic schemas
- **Database:** PostgreSQL 16 with Alembic migrations
- **Cache & Realtime:** Redis 7 (caching, alert triggers, Celery broker)
- **Queue:** Celery with 3 queues (`ingestion`, `ml`, `alerts`) + Beat scheduler

## Quick Start

### Full stack (Docker)
```bash
docker compose up --build        # Start all services
docker compose down              # Stop all services
```

### Frontend only
```bash
cd frontend
npm install
npm run dev                      # http://localhost:3000
npm run build && npm start       # Production build
npm run lint                     # ESLint
```

### Backend only
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload    # http://localhost:8000
```

### Database migrations
```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Celery
```bash
cd backend
celery -A app.tasks.worker worker --loglevel=info -Q ingestion,ml,alerts
celery -A app.tasks.worker beat --loglevel=info
```

### Environment Variables
Set in `backend/.env`:
```
DATABASE_URL=postgresql://scoutlens:scoutlens@localhost:5432/scoutlens
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
FOOTBALL_DATA_API_KEY=your_api_key_here
DEBUG=true
```

Set in `frontend/.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

---

## Database Schema

13 tables + 1 junction table. Normalized relational schema. Migrations: `001_initial_schema` → `002_add_raw_data_tables` → `003_expand_match_stats` → `004_add_performance_predictions` → `005_create_normalized_tables` → `006_backfill_normalized_data` → `007_add_performance_indexes`

| Table | Purpose | Key Fields |
|-------|---------|------------|
| `players` | Core player records | name, age, nationality, position, team_id (FK→teams), current_club, league, market_value, is_tracked |
| `teams` | Normalized team entities | external_id, name (unique), short_name, country, crest_url |
| `competitions` | Normalized competition entities | external_id, name, code (unique), country, type |
| `matches` | Normalized match records | external_id, competition_id (FK→competitions), home_team_id (FK→teams), away_team_id (FK→teams), match_date, matchday, status, home_score, away_score |
| `player_match_stats` | Per-match performance data (renamed from match_stats) | player_id, match_id (FK→matches), match_date, opponent, competition, venue, result, goals, assists, xg, xa, 30+ stat columns, rating |
| `aggregated_metrics` | Pre-computed metrics cache | player_id (FK→players), competition_id (FK→competitions, nullable), period_type, 18 per-90 fields, 11 rolling avg fields, form_score/trend, composite rating fields. Unique on (player_id, competition_id, period_type) |
| `tags` | Labels like "Wonderkid" | name, color (hex) |
| `player_tags` | Many-to-many junction | player_id, tag_id |
| `alerts` | Breakout/form notifications | player_id, alert_type, severity, message |
| `value_predictions` | ML value forecasts | player_id, predicted_value_3m/6m/12m, confidence, trend |
| `raw_api_responses` | Raw JSON from external APIs | source, endpoint, resource_type, raw_json |
| `performance_predictions` | ML performance forecasts | player_id, predicted_rating, predicted_rating_low/high, trend, confidence, model_used, cluster_id, similar_player_ids |
| `ingestion_logs` | Job run tracking | job_type, status, records_fetched/created/updated |

---

## Features

### 1. Player Tracking System

Admin can add/remove players to track, assign tags (e.g., "Wonderkid", "Transfer Target"), filter by position/tracked status, and search by name/club/nationality.

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/players` | List with filters, pagination |
| `POST` | `/api/v1/players` | Add player (with optional tag_ids) |
| `GET` | `/api/v1/players/{id}` | Get player details |
| `PATCH` | `/api/v1/players/{id}` | Update player info |
| `DELETE` | `/api/v1/players/{id}` | Remove player |
| `POST` | `/api/v1/players/{id}/track` | Start tracking |
| `POST` | `/api/v1/players/{id}/untrack` | Stop tracking |
| `PUT` | `/api/v1/players/{id}/tags` | Assign tags |
| `DELETE` | `/api/v1/players/{id}/tags/{tag_id}` | Remove a tag |
| `GET` | `/api/v1/players/search?q=` | Search players (paginated) |
| `GET` | `/api/v1/tags` | List all tags (paginated, default size=100) |
| `POST` | `/api/v1/tags` | Create tag |
| `DELETE` | `/api/v1/tags/{id}` | Delete tag |

**Key Files:**

| Layer | Files |
|-------|-------|
| Model | `backend/app/models/player.py` (Player, Tag, player_tags) |
| Schema | `backend/app/schemas/player.py`, `tag.py` |
| Service | `backend/app/services/player_service.py` |
| Routes | `backend/app/api/routes/players.py`, `tags.py` |
| Frontend | `frontend/src/app/players/page.tsx`, `players/[id]/page.tsx` |
| Components | `PlayerCard.tsx`, `AddPlayerModal.tsx`, `TagManager.tsx` |

---

### 2. Data Ingestion Pipeline

Fetches data from football-data.org (free tier, rate-limited 10 req/min), stores raw JSON for audit/reprocessing, and processes into player + match records. Runs on-demand via API or on a 24h Celery Beat schedule.

**Ingestion methods:**
- `ingest_matches()` — per-player match records with goals/assists from match data
- `ingest_scorers()` — top scorers → creates players + season summary stats
- `ingest_team_squad()` — imports full team squad as player records
- `ingest_full_competition()` — matches + scorers combined

**Default competitions:** PL (Premier League), BL1 (Bundesliga), SA (Serie A), PD (La Liga), FL1 (Ligue 1), CL (Champions League)

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `POST` | `/api/v1/ingestion/competition` | Trigger single competition |
| `POST` | `/api/v1/ingestion/all` | Trigger all default competitions |
| `POST` | `/api/v1/ingestion/matches` | Matches only (with date range) |
| `POST` | `/api/v1/ingestion/scorers` | Scorers only |
| `POST` | `/api/v1/ingestion/team-squad` | Import full team squad |
| `GET` | `/api/v1/ingestion/status/{task_id}` | Check Celery task status |
| `GET` | `/api/v1/ingestion/logs` | Paginated job history (filter: status, job_type) |

**Key Files:**

| Layer | Files |
|-------|-------|
| API Client | `backend/app/services/football_data_client.py` |
| Orchestration | `backend/app/services/ingestion_service.py` |
| Celery Tasks | `backend/app/tasks/ingestion.py` |
| Routes | `backend/app/api/routes/ingestion.py` |
| Schema | `backend/app/schemas/ingestion.py` |
| Model | `backend/app/models/raw_data.py` |
| Frontend | `frontend/src/components/dashboard/IngestionPanel.tsx` |

---

### 3. Match-by-Match Player Tracking

Stores detailed per-match stats with xG/xA support. Users can view full match history filtered by competition, date range, opponent, and venue, with tabbed stat categories.

**Stats tracked per match:** minutes, goals, assists, xG, xA, shots (total/on target), passes (completed/attempted/accuracy), key passes, crosses, long balls, dribbles (completed/attempted), touches, tackles, interceptions, clearances, blocks, aerial duels (won/lost), yellow/red cards, fouls (committed/drawn), rating, venue, result, starter status

**Frontend tabs:** Attacking | Passing | Defensive | Discipline

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/players/{id}/matches` | Filtered + paginated match history |
| `GET` | `/api/v1/players/{id}/matches/summary` | Aggregated season summary |
| `GET` | `/api/v1/players/{id}/matches/competitions` | Distinct competitions |
| `GET` | `/api/v1/players/{id}/matches/opponents` | Distinct opponents faced |
| `POST` | `/api/v1/match-stats` | Add single match stat |
| `POST` | `/api/v1/match-stats/bulk` | Bulk create (skips duplicates) |
| `PATCH` | `/api/v1/match-stats/{id}` | Update a match stat |
| `DELETE` | `/api/v1/match-stats/{id}` | Delete a match stat |

**Key Files:**

| Layer | Files |
|-------|-------|
| Model | `backend/app/models/match_stats.py` |
| Schema | `backend/app/schemas/match_stats.py` |
| Service | `backend/app/services/match_stats_service.py` |
| Routes | `backend/app/api/routes/match_stats.py` |
| Frontend | `frontend/src/components/players/MatchHistory.tsx` |

---

### 4. Data Processing & Metrics Engine

Computes derived analytics from raw match stats, giving scouts actionable intelligence instead of raw numbers. All metrics are computed on-the-fly and cached in Redis (TTL 300s), invalidated automatically on match stat create/update/delete.

**Metrics computed:**
- **Per-90 Stats** — 18 counting stats normalized to per-90-minute rates. Excludes 0-minute matches. Guards division by zero.
- **Rolling Averages** — Simple averages over last 5 matches for goals, assists, xG, xA, shots, key passes, tackles, interceptions, pass accuracy, rating, minutes.
- **Form Index** — Exponential-decay weighted score (base 0.85 over last 5 matches). Most recent match gets ~27% weight, oldest ~14%. Trend detection: rising/stable/declining (0.3 threshold comparing first-half vs second-half of window).
- **Position-Normalized Stats** — Per-90 values divided by position baselines for 10 positions (GK, CB, LB, RB, CDM, CM, CAM, LW, RW, ST). 1.0 = position average. CM used as fallback for unknown positions. Aliases: LM→LW, RM→RW, CF→ST.

**Frontend visualization:**
- Form Index badge (color-coded: green ≥7.5, amber ≥6.0, red below) with trend arrow
- Per-90 stats grid with position-normalized color indicators
- Rolling averages compact card
- Position radar chart (Recharts RadarChart, 8 key stats, capped at 3.0x)
- "Limited data" warning when fewer than 5 matches available

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/players/{id}/matches/metrics` | Computed performance metrics (per-90, rolling avg, form index, position-normalized). Alias: `/players/{id}/metrics` |

**Key Files:**

| Layer | Files |
|-------|-------|
| Baselines | `backend/app/services/position_baselines.py` |
| Schema | `backend/app/schemas/metrics.py` |
| Service | `backend/app/services/metrics_service.py` |
| Routes | `backend/app/api/routes/match_stats.py` (metrics endpoint) |
| Frontend | `frontend/src/components/players/PlayerMetrics.tsx` |

---

### 5. Player Dashboard

Unified dashboard view on the player detail page with global filters (competition + date range) that propagate to all sections — charts, metrics, and match history. Replaces the previous disconnected layout where each section managed its own filters independently.

**Dashboard layout (top to bottom):**
1. Player profile card (name, position, club, market value, tags)
2. Global filters bar (competition dropdown + date range pickers)
3. Performance timeline chart (match-by-match line chart with 7 toggleable metrics)
4. Metrics dashboard (form index badge, per-90 grid, rolling averages, position radar)
5. Match history table (with local opponent/venue filters, uses global competition/date)
6. Value prediction placeholder (future ML feature)

**Performance Timeline Chart:**
- Recharts LineChart plotting rating, goals, assists, xG, xA, shots, key passes over time
- Toggleable metric buttons — click to show/hide individual lines
- xG and xA shown as dashed lines; tooltip shows opponent name + match date
- Chronological order (oldest to newest, left to right)

**Global Filters:**
- Competition dropdown (populated from player's distinct competitions)
- Date range (from/to date pickers)
- Affect all dashboard sections simultaneously: chart, metrics, season summary, match table
- MatchHistory retains local-only opponent + venue filters for table-specific filtering

**Backend enhancements:**
- Summary and metrics endpoints now accept `date_from`/`date_to` query params
- Metrics cache key expanded to `metrics:{player_id}:{comp}:{date_from}:{date_to}` — wildcard invalidation still works

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/players/{id}/matches/trend` | Lightweight match-by-match data for charting (chronological). Alias: `/players/{id}/trend` |

**Key Files:**

| Layer | Files |
|-------|-------|
| Schema | `backend/app/schemas/match_stats.py` (MatchTrendPoint, MatchTrendResponse) |
| Service | `backend/app/services/match_stats_service.py` (get_player_match_trend) |
| Routes | `backend/app/api/routes/match_stats.py` (trend endpoint + date params on summary/metrics) |
| Frontend | `frontend/src/components/players/DashboardFilters.tsx` |
| Frontend | `frontend/src/components/charts/PerformanceChart.tsx` (refactored) |
| Frontend | `frontend/src/app/players/[id]/page.tsx` (dashboard orchestrator) |

---

### 6. Alerts & Breakout Detection System

Rule-based detection engine that automatically flags notable performance patterns in tracked players. Runs after each data ingestion (chained via Celery) or on-demand via API. Alerts are persisted in the `alerts` table and cached in Redis for dashboard display.

**Detection rules:**

| Type | Condition | Severity |
|------|-----------|----------|
| `breakout` | 3+ consecutive matches with rating ≥ 7.5, OR form index ≥ 8.0 + rising trend | High |
| `form_drop` | 3+ consecutive matches with rating < 6.0, OR form index declining + score < 5.5 | Medium |
| `top_form` | Form index in top 5% among all tracked players | High |
| `metric_spike` | Any per-90 stat exceeds 2x position baseline (position-normalized > 2.0) | Medium |

**Deduplication:** Same `(player_id, alert_type)` within 7 days is skipped to prevent noise.

**Dashboard integration:**
- Stats cards now show live data from `GET /dashboard/stats` (tracked players, unread alerts, matches analyzed)
- "Recent Alerts" panel shows up to 10 unread alerts from Redis cache (TTL 600s)
- Alerts page: paginated list with severity/type badges, click-to-mark-read, "Scan Now" button

**Trigger flow:** Ingestion completes → `run_breakout_scan.delay()` → Celery `alerts` queue → scan all tracked players → compute form index, per-90, position-normalized using existing `metrics_service` pure functions → apply detection rules → persist alerts → invalidate Redis cache.

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/alerts` | Paginated alert list (filter: unread_only, severity, alert_type, player_id) |
| `GET` | `/api/v1/alerts/recent` | 10 most recent unread (Redis cached) |
| `GET` | `/api/v1/alerts/unread-count` | Count of unread alerts |
| `POST` | `/api/v1/alerts/{id}/read` | Mark alert as read |
| `POST` | `/api/v1/alerts/scan` | Trigger async breakout scan |
| `GET` | `/api/v1/dashboard/stats` | Live dashboard statistics |

**Key Files:**

| Layer | Files |
|-------|-------|
| Schema | `backend/app/schemas/alert.py` |
| Service | `backend/app/services/alert_service.py` (CRUD + detection engine) |
| Celery Task | `backend/app/tasks/alerts.py` |
| Routes | `backend/app/api/routes/alerts.py` |
| Frontend | `frontend/src/app/alerts/page.tsx` (wired to API) |
| Frontend | `frontend/src/app/page.tsx` (live dashboard stats + recent alerts) |

---

### 7. Player Rating System (Composite Score)

Single at-a-glance composite score (0–100) summarizing a player's overall quality, weighted by position-specific expectations. A CB's tackles matter more than their goals, and vice versa for a ST. Uses the already-computed position-normalized stats — zero redundant computation.

**Composite Score Formula:**

Three categories built from position-normalized stats (1.0 = position average, capped at 3.0):
- **Attack:** goals, xG, shots on target
- **Creativity:** assists, key passes, dribbles completed
- **Defense:** tackles, interceptions, clearances, aerial duels won

Category score = average of capped position-normalized values. Weighted by position:

| Position | Attack | Creativity | Defense |
|----------|--------|------------|---------|
| GK | 5% | 5% | 90% |
| CB | 10% | 10% | 80% |
| LB/RB | 15% | 25% | 60% |
| CDM | 10% | 20% | 70% |
| CM | 20% | 35% | 45% |
| CAM | 30% | 45% | 25% |
| LW/RW | 40% | 40% | 20% |
| ST | 55% | 30% | 15% |

**Scaling:** `min(100, round((weighted_sum / 2.0) * 100))` — 2.0x position average = 100.

**Frontend visualization:**
- **Player detail page:** Full-width composite rating card above the metrics grid. Large circular badge (color-coded: green ≥75, amber ≥50, red below) with three horizontal progress bars showing Attack/Creativity/Defense breakdown + weight percentages. Position context note.
- **Player list page:** Small color-coded badge (32×32 circle) in top-right corner of each player card. Ratings fetched in batch via `Promise.allSettled` after players load.

**Design decisions:**
- Extends existing `PlayerMetrics` response — no new API endpoint. `CompositeRating` field added with defaults for backward compatibility.
- Position weights co-located with position baselines in `position_baselines.py`.
- PlayerCard receives optional `rating` prop — avoids N+1 API calls by batch-fetching from parent page.

**Key Files:**

| Layer | Files |
|-------|-------|
| Baselines + Weights | `backend/app/services/position_baselines.py` (POSITION_WEIGHTS + get_position_weights) |
| Schema | `backend/app/schemas/metrics.py` (CompositeRating, extended PlayerMetrics) |
| Service | `backend/app/services/metrics_service.py` (compute_composite_rating, wired into orchestrator) |
| Frontend Types | `frontend/src/types/index.ts` (CompositeRating interface) |
| Frontend | `frontend/src/components/players/PlayerMetrics.tsx` (rating card) |
| Frontend | `frontend/src/components/players/PlayerCard.tsx` (rating badge) |
| Frontend | `frontend/src/app/players/page.tsx` (batch rating fetch) |

---

### 8. Machine Learning Module

ML-powered performance prediction using XGBoost and Linear Regression, with KMeans clustering for finding similar players. Predicts a player's expected rating for the next 5 matches and classifies their growth trend as Rising, Stable, or Declining.

**ML Architecture:**

A single global model is trained across ALL players (not per-player) using a sliding window approach. For each position `i` in a player's chronological match history (where `i >= 5`), features are extracted from the 5 preceding matches and the target is the rating of match `i`. This yields thousands of training samples from the combined history of all eligible players.

**Feature vector (43 features per sample):**
- Per-90 stats over the window (18): goals, assists, xG, xA, shots, shots on target, key passes, crosses, long balls, dribbles completed, tackles, interceptions, clearances, blocks, aerial duels won, fouls drawn, fouls committed, passes completed
- Rolling averages (11): goals, assists, xG, xA, shots, key passes, tackles, interceptions, pass accuracy, rating, minutes played
- Form features (2): form score (exponential decay weighted), form trend numeric (-1/0/1)
- Trend features (2): rating slope (linear fit), rating standard deviation (volatility)
- Data quality (1): has_xg_data boolean
- Player metadata (10+1): age + position one-hot encoding (10 positions)

**Models:**
- **XGBoost Regressor** — primary model (n_estimators=200, max_depth=6, learning_rate=0.05, regularization). 5-fold cross-validation for MAE
- **Linear Regression** — baseline model. 5-fold CV. The model with lower CV MAE is used for each prediction
- **KMeans Clustering** (8 clusters) — groups players by per-90 stats (StandardScaler normalized). Finds similar player archetypes across positions

**Prediction output:**
- Predicted average rating for next 5 matches (0–10 scale)
- Confidence interval: ±1.5× CV MAE
- Trend classification: predicted rating vs recent 5-match rolling average (±0.3 threshold → Rising/Stable/Declining)
- Confidence score: based on CV MAE, clipped to [0.1, 0.95]
- Similar players: top 5 from same KMeans cluster by Euclidean distance

**Eligibility:** Players need ≥10 matches with valid ratings (rating > 0, excluding SEASON_SUMMARY). Batch prediction runs on tracked players only.

**Persistence:** Models saved via joblib to `backend/app/ml/trained_models/` (not in DB). Predictions stored in `performance_predictions` table. Redis cache with 1-hour TTL (key: `prediction:{player_id}`).

**Frontend:**
- **Predictions page** (`/predictions`): Paginated table showing all player predictions (player name, position, club, predicted rating, trend badge, confidence bar, date). "Train Models" and "Run Predictions" action buttons trigger async Celery tasks
- **Player detail page**: PerformancePredictionCard replaces the ML placeholder. Shows large predicted rating badge (color-coded: green ≥7.5, amber ≥6.0, red below), trend indicator, confidence bar, rating range, model info, and similar players list (linked to their detail pages)

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/predictions` | Paginated list of latest predictions (filter: position, trend, min_confidence) |
| `GET` | `/api/v1/players/{id}/predictions` | Performance prediction for a player |
| `GET` | `/api/v1/players/{id}/similar` | Similar players via KMeans clustering (paginated) |
| `POST` | `/api/v1/predictions/train` | Trigger async model training (Celery ml queue) |
| `POST` | `/api/v1/predictions/predict` | Trigger async batch prediction for tracked players |

**Key Files:**

| Layer | Files |
|-------|-------|
| Feature Engineering | `backend/app/ml/features.py` (sliding window, 43 features) |
| Model Training | `backend/app/ml/models.py` (XGBoost, Linear Regression, KMeans, joblib persistence) |
| Prediction Pipeline | `backend/app/ml/predictor.py` (prediction, trend classification, similar players, batch) |
| DB Model | `backend/app/models/performance_prediction.py` |
| Schema | `backend/app/schemas/prediction.py` |
| Service | `backend/app/services/prediction_service.py` (orchestration, Redis cache, training pipeline) |
| Routes | `backend/app/api/routes/predictions.py` |
| Celery Tasks | `backend/app/tasks/ml.py` (train, predict, train+predict) |
| Frontend | `frontend/src/components/players/PerformancePredictionCard.tsx` |
| Frontend | `frontend/src/app/predictions/page.tsx` (repurposed from shell) |

---

### 9. API Design (Consistency & Completeness)

Comprehensive audit and refactor of all 30+ REST endpoints across 6 route files. Ensures consistent URL naming, pagination on all list endpoints, filtering support, and shared utilities — bringing the API built incrementally across 8 features into a cohesive, standards-compliant REST design.

**URL Standardization:**
- Renamed `/players/{id}/prediction` → `/players/{id}/predictions` (plural, REST convention)
- Added flattened aliases: `/players/{id}/metrics` and `/players/{id}/trend` (alongside existing `/players/{id}/matches/metrics` and `/players/{id}/matches/trend` which remain for backward compatibility)

**Pagination Standardization:**
All list endpoints now return a consistent `{items, total, page, size, pages}` envelope with `page: int = Query(1, ge=1), size: int = Query(20, ge=1, le=100)` validation:

| Endpoint | Before | After |
|----------|--------|-------|
| `/players/search` | Raw `list[Player]` | Paginated `{items, total, page, size, pages}` |
| `/tags` | Raw `list[Tag]` | Paginated (default size=100) |
| `/ingestion/logs` | `limit` param only | Standard `page`/`size` |
| `/players/{id}/similar` | Raw `list[SimilarPlayer]` | Paginated |
| `/predictions` | Bare `page: int = 1` | `Query(1, ge=1)` validated |
| `/alerts` | Inline `ceil()` | Shared `paginate_info()` utility |

**Filtering Added:**

| Endpoint | New Filters |
|----------|-------------|
| `/predictions` | `position`, `trend`, `min_confidence` |
| `/alerts` | `severity`, `alert_type`, `player_id` |
| `/ingestion/logs` | `status`, `job_type` |

**Shared Pagination Utility:**
Created `backend/app/api/utils.py` with `paginate_info(total, page, size)` — replaces duplicated implementations in `player_service.py` and `match_stats_service.py`. All route files now import from the shared utility.

**Dashboard Stats Fix:**
`avg_prediction_accuracy` in `GET /dashboard/stats` now returns the real average confidence from `performance_predictions` table (was hardcoded `0.0`).

**Key Files:**

| Layer | Files |
|-------|-------|
| Shared Utility | `backend/app/api/utils.py` (paginate_info) |
| Routes Modified | `players.py`, `tags.py`, `match_stats.py`, `predictions.py`, `alerts.py`, `ingestion.py` |
| Services Modified | `player_service.py`, `prediction_service.py`, `alert_service.py`, `ingestion_service.py` |
| Schemas Modified | `tag.py` (TagListResponse), `ingestion.py` (IngestionLogListResponse), `prediction.py` (SimilarPlayerListResponse) |
| Frontend | `frontend/src/lib/api.ts` (URL + param updates), 4 components updated for paginated responses |

---

### 10. Database Design (Normalization)

Full relational normalization of the schema. Teams, competitions, and matches — previously stored as denormalized strings across `players.current_club`, `match_stats.competition`, and `match_stats.opponent` — are now proper relational tables with foreign keys. A new `aggregated_metrics` table serves as a persistent cache for pre-computed analytics. The rename from `match_stats` → `player_match_stats` clarifies the table's per-player-per-match nature.

**New Tables:**

| Table | Columns | Notes |
|-------|---------|-------|
| `teams` | id, external_id (unique), name (unique, indexed), short_name, country, crest_url, created_at, updated_at | Canonical team records. External ID from football-data.org |
| `competitions` | id, external_id (unique), name (indexed), code (unique), country, type, created_at | "LEAGUE" or "CUP". Code like "PL", "BL1" |
| `matches` | id, external_id (unique), competition_id (FK), home_team_id (FK), away_team_id (FK), match_date (indexed), matchday, status, home_score, away_score, created_at | Links two teams + a competition per match |
| `aggregated_metrics` | id, player_id (FK), competition_id (FK, nullable), period_type, p90_* (×18), roll_* (×11), form_score, form_trend, composite_* (×4), total_minutes, matches_used, computed_at | Unique on (player_id, competition_id, period_type). NULL competition_id = all competitions |

**Schema Changes to Existing Tables:**
- `players` — Added `team_id` (FK → teams.id, nullable, indexed). Legacy `current_club` and `league` kept during transition.
- `match_stats` → Renamed to `player_match_stats`. Added `match_id` (FK → matches.id, nullable, indexed). Legacy `opponent`, `competition`, `external_match_id` kept during transition.

**Alembic Migrations:**
- `005_create_normalized_tables` — DDL: creates teams, competitions, matches, aggregated_metrics, performance_predictions tables. Adds team_id to players, match_id to player_match_stats. Renames match_stats → player_match_stats.
- `006_backfill_normalized_data` — Data migration: populates teams from players.current_club and match_stats.opponent, competitions from match_stats.competition and players.league, creates match rows from external_match_id groups, backfills FK columns, adds FK constraints.

**Dual-Write Ingestion:**
Ingestion service now writes to both old string columns and new FK columns simultaneously:
- `_find_or_create_team(db, name, external_id)` — upsert team by name
- `_find_or_create_competition(db, name, code, external_id)` — upsert competition by name
- `_find_or_create_match(db, ...)` — upsert match by external_id
- `ingest_matches()`, `ingest_scorers()`, `ingest_team_squad()` all updated to create/lookup normalized entities and set FKs on records

**FK-Based Query Joins:**
Services updated to use relational joins instead of ILIKE string matching:
- `match_stats_service` — competition filter joins through match_id → matches → competitions
- `player_service` — search joins through team_id → teams.name
- `prediction_service` — uses `player.team.name` instead of `player.current_club`
- `get_distinct_competitions()` — queries competitions table via match joins, falls back to string column

**Aggregated Metrics (Persistent Cache Layer):**
Pre-computed metrics stored in DB, refreshed after ingestion via Celery task. Standard queries (no date filters) read from table; custom date ranges still compute on-the-fly.
- `aggregated_metrics_service.py` — `refresh_player_metrics()` computes per-90, rolling averages, form index, composite rating using existing pure functions, upserts into aggregated_metrics table. `refresh_all_tracked()` runs for all tracked players.
- `metrics_service.py` — `get_player_metrics()` tries aggregated_metrics table first for standard queries, falls back to on-the-fly computation for custom date ranges.
- `tasks/metrics.py` — Celery task `refresh_aggregated_metrics` on `ml` queue, chained after ingestion.

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/teams` | Paginated team list (filter: search, country) |
| `GET` | `/api/v1/teams/{id}` | Get team details |
| `GET` | `/api/v1/competitions` | Paginated competition list (filter: search, country, type) |
| `GET` | `/api/v1/competitions/{id}` | Get competition details |
| `GET` | `/api/v1/matches` | Paginated match list (filter: competition_id, team_id, date_from, date_to) |
| `GET` | `/api/v1/matches/{id}` | Get match details |

**Schema Updates:**
- `PlayerResponse` — Added `team_id` and `team_name` fields
- `MatchStatsResponse` — Added `match_id` field
- New: `TeamResponse`, `TeamListResponse`, `CompetitionResponse`, `CompetitionListResponse`, `MatchResponse`, `MatchListResponse`

**Frontend Updates:**
- `types/index.ts` — Added `Team`, `Competition`, `Match` interfaces. Updated `Player` (team_id, team_name) and `MatchStats` (match_id).
- `lib/api.ts` — Added `getTeams`, `getTeam`, `getCompetitions`, `getCompetition`, `getMatches`, `getMatch` API methods.

**Key Files:**

| Layer | Files |
|-------|-------|
| Models | `backend/app/models/team.py`, `competition.py`, `match.py`, `aggregated_metrics.py` |
| Migrations | `backend/alembic/versions/005_create_normalized_tables.py`, `006_backfill_normalized_data.py` |
| Schemas | `backend/app/schemas/team.py`, `competition.py`, `match_schema.py` |
| Routes | `backend/app/api/routes/teams.py`, `competitions.py`, `matches.py` |
| Services | `backend/app/services/aggregated_metrics_service.py`, updated `ingestion_service.py`, `match_stats_service.py`, `player_service.py`, `metrics_service.py`, `prediction_service.py` |
| Celery Tasks | `backend/app/tasks/metrics.py` (refresh_aggregated_metrics) |
| Frontend | `frontend/src/types/index.ts`, `frontend/src/lib/api.ts` |

---

## Frontend Pages

| Route | Page | Status |
|-------|------|--------|
| `/` | Dashboard with live stats, recent alerts panel, ingestion panel | Functional |
| `/players` | Player list with search, filters, add/remove/tag | Functional |
| `/players/[id]` | Player dashboard: profile, global filters, timeline chart, metrics, match table, ML prediction card | Functional |
| `/alerts` | Alerts list with pagination, mark-as-read, scan trigger | Functional |
| `/predictions` | Performance predictions table with Train Models + Run Predictions buttons | Functional |

---

## Project Structure

```
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py                    # FastAPI entry point
│   │   ├── core/
│   │   │   ├── config.py              # Settings (env vars)
│   │   │   ├── database.py            # SQLAlchemy engine + session
│   │   │   ├── redis.py               # Cache helpers
│   │   │   └── celery_app.py          # Celery config + queues
│   │   ├── models/                    # SQLAlchemy models (player, team, competition, match, match_stats, aggregated_metrics, alert, predictions, raw_data)
│   │   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── services/                  # Business logic (aggregated_metrics_service, player_dashboard_service, ingestion_service, metrics_service, etc.)
│   │   ├── api/utils.py               # Shared pagination utility
│   │   ├── api/routes/                # FastAPI routers (players, tags, teams, competitions, matches, match_stats, alerts, predictions, ingestion)
│   │   ├── tasks/                     # Celery tasks (ingestion, alerts, ml, metrics, dashboard)
│   │   └── ml/                        # ML module (features, models, predictor, trained_models/)
│   └── tests/
└── frontend/
    ├── Dockerfile
    ├── src/
    │   ├── app/                       # Next.js App Router pages
    │   ├── components/                # React components
    │   │   ├── layout/                # Sidebar, Header, AppShell, ThemeToggle
    │   │   ├── providers/             # ThemeProvider (dark mode context)
    │   │   ├── ui/                    # Skeleton, Toast
    │   │   ├── dashboard/             # StatsCard, IngestionPanel
    │   │   ├── charts/                # PerformanceChart, ValuePredictionChart
    │   │   └── players/               # PlayerCard, AddPlayerModal, TagManager, MatchHistory, PlayerMetrics, DashboardFilters, PerformancePredictionCard
    │   ├── lib/                       # API client, chart-theme
    │   └── types/index.ts             # TypeScript interfaces
    └── .env.local
```

---

## Decisions Made

- **football-data.org free tier** as primary data source; will migrate to paid APIs later.
- **Raw API responses always stored** before processing for audit/reprocessing.
- Free API doesn't provide per-player minutes or xG/xA — fields exist for future paid API or manual entry.
- Ingestion creates match records for all DB players whose `current_club` matches a team (not just tracked).
- `match_stats.external_match_id` used for deduplication during ingestion.
- **Metrics computed on-the-fly** with Redis caching (not a new DB table) — dataset per player is small (~30-50 matches/season).
- **Exponential decay form index** (base 0.85) — gives recent matches more weight while still considering a window of 5.
- **Position baselines as static Python dict** — 10 positions are fixed domain knowledge, not user-editable.
- **No authentication system yet** — admin operations are open.
- **Dedicated trend endpoint** (`/matches/trend`) rather than reusing paginated match list — charts need lightweight, chronologically-sorted data for all matches without pagination overhead.
- **Global filters on the dashboard** lift competition/date filtering to page level, while match table retains local opponent/venue filters. Mixed-ownership pattern keeps global filters simple without losing granular table filtering.
- **Metrics cache key includes date range** (`metrics:{id}:{comp}:{from}:{to}`) — more cache entries per player, but TTL 300s + wildcard invalidation keep memory bounded.
- **Alert scan triggered after ingestion** (not on a separate timer) — alerts are only meaningful when new data arrives. Also available on-demand via `POST /alerts/scan`.
- **7-day deduplication window** for alerts — same `(player_id, alert_type)` skipped within 7 days to prevent alert fatigue.
- **Redis cache for recent alerts** (`alerts:recent`, TTL 600s) — invalidated on alert create/mark-read. Full paginated list queries DB directly.
- **Reuse metrics_service pure functions** for alert detection — `compute_form_index`, `compute_per90`, `compute_position_normalized` called directly rather than going through the cached orchestrator, avoiding unnecessary Redis round-trips during batch scans.
- **Top 5% form rule** compares across all tracked players — requires minimum 5 tracked players for meaningful percentile calculation.
- **Composite rating extends PlayerMetrics** — no separate endpoint. Computed alongside existing metrics, cached together, backward-compatible via default `CompositeRating()`.
- **Position weights co-located with baselines** in `position_baselines.py` — all position-specific config in one file. Same alias resolution + CM fallback.
- **Batch rating fetch on player list** — parent page fetches metrics for all visible players via `Promise.allSettled`, stores in a Map, passes to cards as prop. Avoids N+1 pattern in child components.
- **2.0x position average = 100** scaling — a player performing at exactly the position average scores 50, double the average scores 100 (capped). Prevents unrealistic scores from outlier stats.

- **New `performance_predictions` table** for ML performance prediction — kept separate from existing `value_predictions` (market value forecasting, future use). Different domain: performance rating prediction vs. monetary value estimation.
- **Single global model** trained across all players (not per-player) — individual players have ~10-25 sliding window samples, insufficient for per-player models. Position one-hot + age let the model learn position-specific patterns.
- **XGBoost as primary, Linear Regression as baseline** — model with lower CV MAE is used per prediction. Provides automatic fallback if XGBoost overfits on small datasets.
- **Sliding window of 5 matches** (consistent with existing rolling averages) — features from matches[i-5:i] predict rating of match[i]. Reuses `compute_per90`, `compute_rolling_averages`, `compute_form_index` from metrics_service.
- **KMeans uses per-90 stats only** (18 features, StandardScaler normalized) — position is NOT a clustering feature, enabling cross-position similarity (e.g., a creative CB clusters with midfielders).
- **Models saved via joblib** to filesystem (`backend/app/ml/trained_models/`), not in DB — binary blobs don't belong in PostgreSQL. `.joblib` files excluded from git.
- **Prediction cache TTL 1 hour** (vs 5 min for metrics) — predictions only change when models are retrained or new batch predictions run, not on every new match.
- **Training and prediction are on-demand** (not automatic after ingestion) — training is expensive and not meaningful on every small data update. Manual Train + Predict buttons on the predictions page.
- **Minimum 10 matches** with valid ratings for prediction eligibility — fewer matches produce unreliable sliding window features.
- **Trend classification uses ±0.3 threshold** matching existing form trend detection — predicted rating vs recent 5-match rolling average.

- **Shared pagination utility** (`backend/app/api/utils.py`) — single `paginate_info()` replacing duplicated implementations in `player_service` and `match_stats_service`. All routes import from the shared utility.
- **All list endpoints return `{items, total, page, size, pages}` envelope** — consistent contract for frontend. Tags default to `size=100` so existing tag dropdowns work without changes.
- **Flattened URL aliases** for `/players/{id}/metrics` and `/players/{id}/trend` — keep existing nested `/matches/metrics` and `/matches/trend` paths working for backward compatibility. Both point to the same handler.
- **Plural `/players/{id}/predictions`** — REST convention, matches the top-level `/predictions` list endpoint.
- **Filtering added to `/predictions`, `/alerts`, `/ingestion/logs`** — server-side filtering on key fields (position, trend, confidence, severity, alert_type, player_id, status, job_type). Keeps API usable without client-side filtering of large datasets.
- **`avg_prediction_accuracy` in dashboard stats** wired to real average confidence from `performance_predictions` table — was hardcoded `0.0` placeholder from before ML was built.
- **`Query(ge=1)` validation** on all `page`/`size` parameters — prevents nonsensical negative/zero page numbers.

- **Dual-write during transition** — new FK columns populated alongside old string columns. No big-bang migration. Legacy columns (`current_club`, `league`, `opponent`, `competition`) kept until Phase 7 cleanup.
- **`aggregated_metrics` as persistent cache layer** — common queries (season, last_5, last_10) read from table. Custom date ranges still computed on-the-fly. Refreshed after ingestion via Celery task on `ml` queue.
- **`SEASON_SUMMARY` handling during normalization** — rows with `opponent = "SEASON_SUMMARY"` get `match_id = NULL`. Queries transition from `opponent != 'SEASON_SUMMARY'` to `match_id IS NOT NULL`.
- **Team dedup by name** — unique constraint on `teams.name`. Spelling variations are a data quality issue handled separately.
- **Match home/away resolution** — during backfill, uses `match_stats.venue` + `player.team_id` to determine which team is home vs away.
- **Table rename `match_stats` → `player_match_stats`** — clarifies the per-player-per-match nature of the data. Done in migration 005 via Alembic `op.rename_table`.
- **Aggregated metrics refresh chained after ingestion** — `refresh_aggregated_metrics.delay()` called alongside `run_breakout_scan.delay()` after each competition ingestion.
- **`metrics_service` reads from aggregated table first** — for standard queries (no date range, no competition filter), reads pre-computed results. Falls back to on-the-fly for custom queries. Transparent to API consumers.
- **Backward-compatible API** — new FK-based fields (`team_id`, `team_name`, `match_id`) added alongside existing string fields. String fields removed only in Phase 7.
- **Predictions kept separate** — `performance_predictions` and `value_predictions` remain distinct tables with different schemas/ML pipelines. No merge.

- **Tiered cache TTLs** — 60s (player lists), 120s (dashboard stats), 300s (metrics/summaries/predictions), 600s (competitions/opponents per player), 900s (teams/competitions reference data), 3600s (predictions per player). TTLs balance freshness with DB load.
- **Composite dashboard endpoint** (`GET /players/{id}/dashboard`) — bundles player, metrics, summary, trend, competitions, and prediction into one response. Frontend makes 2 requests on load (dashboard + tags) and 1 on filter change, down from 5-8.
- **`invalidate_player_data_caches(player_id)`** — centralized invalidation helper in match_stats_service clears summary, trend, competitions, opponents, player_dashboard, and dashboard:stats caches. Called from all 4 CRUD functions.
- **Dashboard stats cache invalidated broadly** — cleared on alert create/read, match stat CRUD, and player track/untrack. Better to over-invalidate a 120s cache than serve stale dashboard data.
- **N+1 fixes use Python-side grouping** — for alert scanning and aggregated metrics refresh, fetch all data in one query then group by player_id/competition_id in Python with `defaultdict`. Avoids N+1 SELECTs while keeping code simple.
- **Composite indexes with DESC** — `ix_pms_player_date` and `ix_pp_player_created` use raw SQL in Alembic (`op.execute(text(...))`) since `op.create_index` doesn't support column ordering.
- **Celery worker hardening** — `task_time_limit=600`, `task_acks_late=True`, `worker_max_tasks_per_child=100`, `worker_prefetch_multiplier=1`. Prevents runaway tasks, memory leaks, and unfair scheduling.
- **Dashboard pre-warm task** — `precompute_dashboards` runs after ingestion alongside alert scan and metrics refresh. Warms Redis cache for all tracked players so first dashboard load is fast.
- **Frontend components accept optional `data` props** — `PlayerMetrics` and `PerformancePredictionCard` skip internal fetch when data is passed from parent. MatchHistory keeps its own fetch due to independent pagination.
- **Predictions list cache invalidated on batch prediction** — `cache_delete_pattern("predictions:list:*")` called after `predict_batch()`. Training alone doesn't invalidate (predictions must be re-run to see new model results).

---

### 11. Performance & Scalability

Comprehensive performance optimization across database queries, Redis caching, background workers, and frontend API efficiency. Reduces player detail page from 5-8 API calls to 2 on initial load and 1 on filter change. Adds tiered caching with TTLs, database indexes on hot query paths, eliminates N+1 query patterns, hardens Celery worker configuration, and introduces a composite dashboard endpoint that bundles all player data into a single response.

**Phase 1: Database Indexes + N+1 Fixes**

Alembic migration `007_add_performance_indexes` adds 8 indexes:

| Index | Table | Columns | Rationale |
|-------|-------|---------|-----------|
| `ix_players_updated_at` | players | updated_at | ORDER BY in player list |
| `ix_pms_opponent` | player_match_stats | opponent | ILIKE filter + ORDER BY |
| `ix_pp_predicted_rating` | performance_predictions | predicted_rating | ORDER BY in predictions list |
| `ix_alerts_is_read` | alerts | is_read | WHERE filter on unread count |
| `ix_alerts_created_at` | alerts | created_at | ORDER BY in alert list |
| `ix_pms_player_date` | player_match_stats | (player_id, match_date DESC) | Every metrics/trend/summary query |
| `ix_alerts_player_read` | alerts | (player_id, is_read) | Unread count per player |
| `ix_pp_player_created` | performance_predictions | (player_id, created_at DESC) | Latest prediction subquery |

N+1 query fixes:

| Service | Before | After |
|---------|--------|-------|
| `prediction_service.get_prediction()` | Per-ID loop for similar players | Batch `SELECT WHERE id IN (...)`, dict lookup |
| `match_stats_service.bulk_create_match_stats()` | Per-item duplicate check SELECT | Pre-fetch all `(player_id, match_date, opponent)` tuples, set membership check |
| `aggregated_metrics_service.refresh_player_metrics()` | Per-competition `_get_match_stats()` call | Fetch all stats once, single joined query for competition_id, group in Python |
| `alert_service.run_full_scan()` | Per-player match stats SELECT | Single `SELECT WHERE player_id IN (tracked_ids)`, group by player_id in Python |

**Phase 2: Redis Caching Expansion**

Tiered TTL configuration in `config.py`:

| TTL | Duration | Usage |
|-----|----------|-------|
| `CACHE_TTL_SHORT` | 60s | Player lists |
| `CACHE_TTL` | 300s | Metrics, summaries, trend, predictions |
| `CACHE_TTL_LONG` | 900s | Reference data (teams, competitions) |
| `CACHE_TTL_DASHBOARD` | 120s | Dashboard stats |

New caches:

| Endpoint | Cache Key | TTL | Invalidation |
|----------|-----------|-----|--------------|
| `GET /dashboard/stats` | `dashboard:stats` | 120s | Alert create/read, match stat CRUD, player track/untrack |
| `GET /players/{id}/matches/summary` | `summary:{pid}:{comp}:{from}:{to}` | 300s | Match stat CRUD |
| `GET /players/{id}/matches/competitions` | `competitions:{pid}` | 600s | Match stat CRUD |
| `GET /players/{id}/matches/opponents` | `opponents:{pid}` | 600s | Match stat CRUD |
| `GET /predictions` | `predictions:list:{page}:{size}:{pos}:{trend}:{conf}` | 300s | Batch prediction run |
| `GET /teams` | `teams:list:{page}:{size}:{search}:{country}` | 900s | Rarely changes |
| `GET /competitions` | `competitions:list:{page}:{size}:{search}:{country}:{type}` | 900s | Rarely changes |
| `GET /players/{id}/dashboard` | `player_dashboard:{pid}:{comp}:{from}:{to}` | 300s | Match stat CRUD, prediction run |

Invalidation helper `invalidate_player_data_caches(player_id)` clears: `summary:{pid}:*`, `trend:{pid}:*`, `competitions:{pid}`, `opponents:{pid}`, `player_dashboard:{pid}:*`, `dashboard:stats`. Called from all match stat CRUD operations.

**Phase 3: Composite Player Dashboard Endpoint**

New `GET /api/v1/players/{id}/dashboard` returns all player data in one response:

```json
{
  "player": { ... },
  "metrics": { "per90": ..., "rolling_averages": ..., "form_index": ..., "composite_rating": ... },
  "summary": { "matches_played": ..., "total_goals": ..., ... },
  "trend": { "points": [...], "total_matches": ... },
  "competitions": ["Premier League", "Champions League"],
  "prediction": { "predicted_rating": ..., "trend": ..., ... }
}
```

Supports `?competition=&date_from=&date_to=` query params. Cached in Redis (TTL 300s).

**Phase 4: Celery Worker Hardening**

| Setting | Value | Purpose |
|---------|-------|---------|
| `task_time_limit` | 600s | Hard kill after 10 min |
| `task_soft_time_limit` | 540s | Soft warning at 9 min |
| `worker_max_tasks_per_child` | 100 | Restart worker after 100 tasks (leak prevention) |
| `worker_prefetch_multiplier` | 1 | Fair scheduling |
| `task_acks_late` | True | Re-deliver if worker crashes |
| `task_reject_on_worker_lost` | True | Don't lose tasks |

New `dashboard` task queue routes to `ml` queue. `precompute_dashboards` task warms dashboard cache for all tracked players, chained after ingestion alongside alert scan and metrics refresh.

**Phase 5: Frontend Optimization**

| Metric | Before | After |
|--------|--------|-------|
| API calls on initial load | 5-8 (player, tags, trend, metrics, matches, summary, prediction, competitions) | 2 (dashboard + tags) |
| API calls on filter change | 4-5 (trend, metrics, summary, competitions) | 1 (dashboard) |
| Component data ownership | Each component fetches its own data | Parent passes data via props from composite response |

`PlayerMetrics` and `PerformancePredictionCard` accept optional `data` props — when provided, skip their internal API calls. MatchHistory keeps its own fetch (has pagination + local filters).

**API Endpoints:**

| Method | Endpoint | Action |
|--------|----------|--------|
| `GET` | `/api/v1/players/{id}/dashboard` | Composite player dashboard (metrics + summary + trend + competitions + prediction) |

**Key Files:**

| Layer | Files |
|-------|-------|
| Migration | `backend/alembic/versions/007_add_performance_indexes.py` |
| Config | `backend/app/core/config.py` (TTL tiers), `backend/app/core/celery_app.py` (hardened) |
| Service | `backend/app/services/player_dashboard_service.py` (new), `match_stats_service.py`, `prediction_service.py`, `alert_service.py`, `aggregated_metrics_service.py`, `player_service.py` (all updated) |
| Schema | `backend/app/schemas/player_dashboard.py` (new) |
| Routes | `backend/app/api/routes/players.py`, `teams.py`, `competitions.py`, `alerts.py` (caching added) |
| Celery Tasks | `backend/app/tasks/dashboard.py` (new), `ingestion.py` (chaining updated) |
| Worker | `backend/app/tasks/worker.py` (dashboard task registered) |
| Frontend Types | `frontend/src/types/index.ts` (PlayerDashboard) |
| Frontend API | `frontend/src/lib/api.ts` (getPlayerDashboard) |
| Frontend Page | `frontend/src/app/players/[id]/page.tsx` (composite endpoint) |
| Frontend Components | `PlayerMetrics.tsx`, `PerformancePredictionCard.tsx` (optional data props) |

---

### 12. UI/UX Requirements

Comprehensive UI/UX overhaul adding dark mode, skeleton loading states, responsive sidebar, chart theming, toast notifications, and URL-persisted filters. Transforms the raw functional frontend into a polished, modern dashboard suitable for professional scouts and analysts.

**Dark Mode:**
- Class-based dark mode using Tailwind v4 `@custom-variant dark (&:where(.dark, .dark *))` — NO `tailwind.config.ts` needed
- `ThemeProvider` React context reads from `localStorage("scoutlens-theme")`, falls back to system preference via `prefers-color-scheme`
- Anti-flash `<script>` in `<head>` reads localStorage before paint to prevent white flash on dark-mode pages
- `ThemeToggle` button (sun/moon icon) in Header
- All 20+ components updated with `dark:` variant classes (pattern: `bg-white dark:bg-gray-800`, `border-gray-100 dark:border-gray-700`)

**Chart Theming:**
- `chart-theme.ts` utility provides theme-aware colors for Recharts (grid, axis, tooltip)
- `PerformanceChart` (LineChart) and `PlayerMetrics` (RadarChart) both use `useTheme()` + `getChartColors()` for dynamic colors

**Skeleton Loading:**
- 7 reusable skeleton variants: `Skeleton`, `SkeletonCard`, `SkeletonTable`, `SkeletonChart`, `SkeletonMetrics`, `SkeletonProfile`, `SkeletonStatsGrid`
- Replaces all "Loading..." text across every page and component with animated pulse placeholders
- Uses Tailwind `animate-pulse` + `bg-gray-200 dark:bg-gray-700`

**Responsive Sidebar:**
- `AppShell` component manages sidebar state (open/closed on mobile)
- Desktop (`lg:` and above): sidebar always visible, content offset via `lg:ml-64`
- Mobile: hamburger button in Header, sidebar slides in as overlay with backdrop, closes on nav click or backdrop click
- Smooth `transition-transform duration-300` animation

**Toast Notifications:**
- Lightweight toast system via React context (`ToastProvider`)
- Success (green), error (red), info (blue) variants with auto-dismiss (3s)
- Used for: track/untrack, tag assign/remove, ingestion trigger, alert scan, ML training, batch prediction
- CSS `animate-slide-in` animation

**URL-Persisted Filters:**
- Players page: position, tracked status, search query, and page number synced to URL via `useSearchParams()` + `router.replace()`
- Player detail page: competition and date range filters persisted in URL
- Page refresh preserves filter state

**Dashboard Improvements:**
- Dynamic notification badge in Header — fetches unread alert count via `api.getUnreadAlertCount()`, shows count or "99+", hides when 0
- Real Alert Overview chart replacing placeholder — shows alert counts by type with stacked severity bars

**Key Files:**

| Layer | Files |
|-------|-------|
| Theme Infrastructure | `frontend/src/components/providers/ThemeProvider.tsx`, `frontend/src/components/layout/ThemeToggle.tsx` |
| Chart Theme | `frontend/src/lib/chart-theme.ts` |
| Skeleton Components | `frontend/src/components/ui/Skeleton.tsx` |
| Responsive Layout | `frontend/src/components/layout/AppShell.tsx` |
| Toast System | `frontend/src/components/ui/Toast.tsx` |
| CSS | `frontend/src/app/globals.css` (dark mode variant, slide-in animation) |
| Layout | `frontend/src/app/layout.tsx` (ThemeProvider + ToastProvider + AppShell + anti-flash script) |
| Modified Components | All 20+ frontend components (dark mode + skeletons + toasts) |

---

## Pending / Future Features

- **ML Value Prediction** — `value_predictions` table exists with market value columns. Can be trained separately from performance prediction using different features (age, league, transfer history).
- **Advanced Stats Ingestion** — SofaScore scraping for xG/xA and detailed per-match data (paid APIs)
