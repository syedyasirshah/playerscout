"""
Expected per-90-minute stat baselines by position.

Values are approximate top-5-league averages and serve as reference points
for position-relative normalization. A normalized score of 1.0 means the
player performs at the expected rate for their position; 2.0 is double.

These are tunable constants — adjust as better population data becomes available.
"""

POSITION_BASELINES: dict[str, dict[str, float]] = {
    "GK": {
        "goals": 0.00, "assists": 0.01, "xg": 0.00, "shots": 0.02,
        "shots_on_target": 0.01, "key_passes": 0.2, "dribbles_completed": 0.1,
        "tackles": 0.1, "interceptions": 0.3, "clearances": 1.2,
        "aerial_duels_won": 0.8, "passes_completed": 28.0,
    },
    "CB": {
        "goals": 0.05, "assists": 0.03, "xg": 0.04, "shots": 0.5,
        "shots_on_target": 0.2, "key_passes": 0.3, "dribbles_completed": 0.3,
        "tackles": 2.5, "interceptions": 2.0, "clearances": 5.0,
        "aerial_duels_won": 4.0, "passes_completed": 45.0,
    },
    "LB": {
        "goals": 0.04, "assists": 0.10, "xg": 0.04, "shots": 0.5,
        "shots_on_target": 0.2, "key_passes": 0.8, "dribbles_completed": 1.0,
        "tackles": 2.8, "interceptions": 1.8, "clearances": 2.5,
        "aerial_duels_won": 1.5, "passes_completed": 42.0,
    },
    "RB": {
        "goals": 0.04, "assists": 0.10, "xg": 0.04, "shots": 0.5,
        "shots_on_target": 0.2, "key_passes": 0.8, "dribbles_completed": 1.0,
        "tackles": 2.8, "interceptions": 1.8, "clearances": 2.5,
        "aerial_duels_won": 1.5, "passes_completed": 42.0,
    },
    "CDM": {
        "goals": 0.05, "assists": 0.06, "xg": 0.05, "shots": 0.7,
        "shots_on_target": 0.3, "key_passes": 0.6, "dribbles_completed": 0.8,
        "tackles": 3.2, "interceptions": 2.2, "clearances": 2.0,
        "aerial_duels_won": 2.0, "passes_completed": 48.0,
    },
    "CM": {
        "goals": 0.10, "assists": 0.10, "xg": 0.10, "shots": 1.2,
        "shots_on_target": 0.5, "key_passes": 1.0, "dribbles_completed": 1.2,
        "tackles": 2.2, "interceptions": 1.5, "clearances": 1.2,
        "aerial_duels_won": 1.8, "passes_completed": 45.0,
    },
    "CAM": {
        "goals": 0.20, "assists": 0.18, "xg": 0.22, "shots": 2.0,
        "shots_on_target": 0.9, "key_passes": 1.8, "dribbles_completed": 1.8,
        "tackles": 1.2, "interceptions": 0.8, "clearances": 0.5,
        "aerial_duels_won": 1.0, "passes_completed": 38.0,
    },
    "LW": {
        "goals": 0.30, "assists": 0.15, "xg": 0.32, "shots": 2.5,
        "shots_on_target": 1.1, "key_passes": 1.2, "dribbles_completed": 2.0,
        "tackles": 0.8, "interceptions": 0.5, "clearances": 0.3,
        "aerial_duels_won": 0.8, "passes_completed": 30.0,
    },
    "RW": {
        "goals": 0.30, "assists": 0.15, "xg": 0.32, "shots": 2.5,
        "shots_on_target": 1.1, "key_passes": 1.2, "dribbles_completed": 2.0,
        "tackles": 0.8, "interceptions": 0.5, "clearances": 0.3,
        "aerial_duels_won": 0.8, "passes_completed": 30.0,
    },
    "ST": {
        "goals": 0.45, "assists": 0.12, "xg": 0.50, "shots": 3.2,
        "shots_on_target": 1.4, "key_passes": 0.8, "dribbles_completed": 1.5,
        "tackles": 0.8, "interceptions": 0.4, "clearances": 0.3,
        "aerial_duels_won": 2.5, "passes_completed": 25.0,
    },
}

# Composite rating weights per position (attack, creativity, defense — must sum to 1.0)
POSITION_WEIGHTS: dict[str, dict[str, float]] = {
    "GK":  {"attack": 0.05, "creativity": 0.05, "defense": 0.90},
    "CB":  {"attack": 0.10, "creativity": 0.10, "defense": 0.80},
    "LB":  {"attack": 0.15, "creativity": 0.25, "defense": 0.60},
    "RB":  {"attack": 0.15, "creativity": 0.25, "defense": 0.60},
    "CDM": {"attack": 0.10, "creativity": 0.20, "defense": 0.70},
    "CM":  {"attack": 0.20, "creativity": 0.35, "defense": 0.45},
    "CAM": {"attack": 0.30, "creativity": 0.45, "defense": 0.25},
    "LW":  {"attack": 0.40, "creativity": 0.40, "defense": 0.20},
    "RW":  {"attack": 0.40, "creativity": 0.40, "defense": 0.20},
    "ST":  {"attack": 0.55, "creativity": 0.30, "defense": 0.15},
}

# Aliases for less common position labels
_ALIASES = {"LM": "LW", "RM": "RW", "CF": "ST"}


def get_baselines(position: str) -> dict[str, float]:
    """Return per-90 baselines for a position, falling back to CM for unknowns."""
    pos = _ALIASES.get(position, position)
    return POSITION_BASELINES.get(pos, POSITION_BASELINES["CM"])


def get_position_weights(position: str) -> dict[str, float]:
    """Return composite rating weights for a position, falling back to CM for unknowns."""
    pos = _ALIASES.get(position, position)
    return POSITION_WEIGHTS.get(pos, POSITION_WEIGHTS["CM"])
