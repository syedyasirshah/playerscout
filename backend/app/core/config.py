from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "ScoutLens API"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    # PostgreSQL
    DATABASE_URL: str = "postgresql://scoutlens:scoutlens@localhost:5432/scoutlens"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL: int = 300  # 5 minutes (default)
    CACHE_TTL_SHORT: int = 60  # player lists
    CACHE_TTL_LONG: int = 900  # reference data (teams, competitions)
    CACHE_TTL_DASHBOARD: int = 120  # dashboard stats

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # Football Data API (football-data.org free tier)
    FOOTBALL_DATA_API_KEY: str = ""
    FOOTBALL_DATA_BASE_URL: str = "https://api.football-data.org/v4"
    FOOTBALL_DATA_RATE_LIMIT: int = 10  # requests per minute (free tier)

    # Ingestion settings
    INGESTION_BATCH_SIZE: int = 50
    INGESTION_DEFAULT_COMPETITIONS: list[str] = [
        "PL", "BL1", "SA", "PD", "FL1", "CL"
    ]  # Premier League, Bundesliga, Serie A, La Liga, Ligue 1, Champions League

    # ML settings
    ML_MIN_MATCHES: int = 10
    ML_WINDOW_SIZE: int = 5
    ML_PREDICTION_CACHE_TTL: int = 3600  # 1 hour
    ML_KMEANS_CLUSTERS: int = 8
    ML_SIMILAR_PLAYERS_COUNT: int = 5

    class Config:
        env_file = ".env"


settings = Settings()
