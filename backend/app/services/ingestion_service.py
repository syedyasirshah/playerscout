"""
Ingestion service — orchestrates fetching from football-data.org,
storing raw API responses, and upserting processed data into our models.
"""

import json
import logging
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.competition import Competition
from app.models.match import Match
from app.models.match_stats import MatchStats
from app.models.player import Player
from app.models.raw_data import IngestionLog, RawAPIResponse
from app.models.team import Team
from app.services import football_data_client as fdc

logger = logging.getLogger(__name__)

SOURCE = "football-data.org"


# --- Helpers ---

def _store_raw(db: Session, endpoint: str, resource_type: str,
               resource_id: str | None, status_code: int, body: dict) -> RawAPIResponse:
    raw = RawAPIResponse(
        source=SOURCE,
        endpoint=endpoint,
        resource_type=resource_type,
        resource_id=resource_id,
        raw_json=json.dumps(body, default=str),
        status_code=status_code,
    )
    db.add(raw)
    db.flush()
    return raw


def _start_log(db: Session, job_type: str) -> IngestionLog:
    log = IngestionLog(
        job_type=job_type,
        status="running",
        source=SOURCE,
    )
    db.add(log)
    db.flush()
    return log


def _finish_log(db: Session, log: IngestionLog, status: str = "completed",
                error: str | None = None) -> None:
    log.status = status
    log.error_message = error
    log.finished_at = datetime.now(timezone.utc)
    db.flush()


def _find_or_create_player(db: Session, person: dict, team_name: str,
                           competition_name: str,
                           team_obj: Team | None = None) -> Player:
    """Find a player by name+club or create a stub record."""
    name = person.get("name", "Unknown")
    nationality = person.get("nationality", "Unknown")
    position = _map_position(person.get("position"))
    dob = person.get("dateOfBirth")
    age = _calc_age(dob) if dob else 0

    # Try to match by name + club
    player = db.execute(
        select(Player).where(
            Player.name == name,
            Player.current_club == team_name,
        )
    ).scalar_one_or_none()

    if player:
        # Update mutable fields
        if age:
            player.age = age
        if team_obj and not player.team_id:
            player.team_id = team_obj.id
        return player

    player = Player(
        name=name,
        age=age,
        nationality=nationality,
        position=position,
        current_club=team_name,
        league=competition_name,
        team_id=team_obj.id if team_obj else None,
        is_tracked=False,
    )
    db.add(player)
    db.flush()
    return player


def _find_or_create_team(
    db: Session, name: str, external_id: int | None = None,
    short_name: str | None = None, country: str | None = None,
    crest_url: str | None = None,
) -> Team:
    """Find a team by name or create it. Updates external_id if provided."""
    team = db.execute(
        select(Team).where(Team.name == name)
    ).scalar_one_or_none()
    if team:
        if external_id and not team.external_id:
            team.external_id = external_id
        if short_name and not team.short_name:
            team.short_name = short_name
        if country and not team.country:
            team.country = country
        if crest_url and not team.crest_url:
            team.crest_url = crest_url
        return team
    team = Team(
        name=name, external_id=external_id,
        short_name=short_name, country=country, crest_url=crest_url,
    )
    db.add(team)
    db.flush()
    return team


def _find_or_create_competition(
    db: Session, name: str, code: str | None = None,
    external_id: int | None = None, country: str | None = None,
    comp_type: str | None = None,
) -> Competition:
    """Find a competition by name or create it."""
    comp = db.execute(
        select(Competition).where(Competition.name == name)
    ).scalar_one_or_none()
    if comp:
        if code and not comp.code:
            comp.code = code
        if external_id and not comp.external_id:
            comp.external_id = external_id
        return comp
    comp = Competition(
        name=name, code=code, external_id=external_id,
        country=country, type=comp_type,
    )
    db.add(comp)
    db.flush()
    return comp


def _find_or_create_match(
    db: Session, external_id: int | None,
    competition_id: int, home_team_id: int, away_team_id: int,
    match_date: date, matchday: int | None = None,
    home_score: int | None = None, away_score: int | None = None,
) -> Match:
    """Find a match by external_id or create it."""
    if external_id:
        m = db.execute(
            select(Match).where(Match.external_id == external_id)
        ).scalar_one_or_none()
        if m:
            if home_score is not None and m.home_score is None:
                m.home_score = home_score
                m.away_score = away_score
            return m
    m = Match(
        external_id=external_id,
        competition_id=competition_id,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        match_date=match_date,
        matchday=matchday,
        home_score=home_score,
        away_score=away_score,
    )
    db.add(m)
    db.flush()
    return m


def _map_position(pos: str | None) -> str:
    if not pos:
        return "?"
    mapping = {
        "Goalkeeper": "GK",
        "Centre-Back": "CB",
        "Left-Back": "LB",
        "Right-Back": "RB",
        "Defensive Midfield": "CDM",
        "Central Midfield": "CM",
        "Attacking Midfield": "CAM",
        "Left Midfield": "LM",
        "Right Midfield": "RM",
        "Left Winger": "LW",
        "Right Winger": "RW",
        "Centre-Forward": "ST",
        "Offence": "ST",
        "Midfield": "CM",
        "Defence": "CB",
    }
    return mapping.get(pos, pos[:5])


def _calc_age(dob_str: str) -> int:
    try:
        dob = date.fromisoformat(dob_str)
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except (ValueError, TypeError):
        return 0


# --- Public ingestion methods ---

def ingest_matches(
    competition_code: str,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str = "FINISHED",
) -> dict:
    """
    Fetch finished matches for a competition.
    Creates per-player match stat records for every player in our DB whose
    current_club matches one of the teams in the match.
    """
    db = SessionLocal()
    log = _start_log(db, f"matches:{competition_code}")
    try:
        status_code, body = fdc.get_matches(
            competition_code, date_from=date_from, date_to=date_to, status=status
        )
        _store_raw(db, f"/competitions/{competition_code}/matches",
                   "matches", competition_code, status_code, body)

        if status_code != 200:
            _finish_log(db, log, "failed", f"API returned {status_code}")
            db.commit()
            return {"status": "failed", "error": f"API {status_code}"}

        matches = body.get("matches", [])
        log.records_fetched = len(matches)

        competition_name = body.get("competition", {}).get("name", competition_code)
        comp_data = body.get("competition", {})
        competition_obj = _find_or_create_competition(
            db, name=competition_name,
            code=comp_data.get("code") or competition_code,
            external_id=comp_data.get("id"),
            country=comp_data.get("area", {}).get("name"),
            comp_type=comp_data.get("type"),
        )
        created = 0

        for match in matches:
            match_id_ext = str(match.get("id", ""))
            match_ext_int = match.get("id")
            match_date_str = match.get("utcDate", "")[:10]
            try:
                match_date_val = date.fromisoformat(match_date_str)
            except ValueError:
                continue

            home = match.get("homeTeam", {})
            away = match.get("awayTeam", {})
            score = match.get("score", {}).get("fullTime", {})
            home_goals = score.get("home", 0) or 0
            away_goals = score.get("away", 0) or 0
            result_str = f"{home_goals}-{away_goals}"

            # Create/lookup normalized teams
            home_team = _find_or_create_team(
                db, name=home.get("name", "Unknown"),
                external_id=home.get("id"),
                short_name=home.get("shortName"),
                crest_url=home.get("crest"),
            )
            away_team = _find_or_create_team(
                db, name=away.get("name", "Unknown"),
                external_id=away.get("id"),
                short_name=away.get("shortName"),
                crest_url=away.get("crest"),
            )

            # Create/lookup normalized match
            match_obj = _find_or_create_match(
                db, external_id=match_ext_int,
                competition_id=competition_obj.id,
                home_team_id=home_team.id,
                away_team_id=away_team.id,
                match_date=match_date_val,
                matchday=match.get("matchday"),
                home_score=home_goals,
                away_score=away_goals,
            )

            # Store raw match detail
            _store_raw(db, f"/matches/{match_id_ext}", "match",
                       match_id_ext, status_code, match)

            # Process goal scorers from match data
            match_goals = match.get("goals", [])
            player_goal_map: dict[str, dict[str, int]] = {}
            for goal in match_goals:
                scorer = goal.get("scorer", {})
                assist = goal.get("assist", {})
                if scorer and scorer.get("name"):
                    entry = player_goal_map.setdefault(scorer["name"], {"goals": 0, "assists": 0})
                    entry["goals"] += 1
                if assist and assist.get("name"):
                    entry = player_goal_map.setdefault(assist["name"], {"goals": 0, "assists": 0})
                    entry["assists"] += 1

            # Create per-player match records for both teams
            for team_data, team_obj, goals_for, goals_against, is_home in [
                (home, home_team, home_goals, away_goals, True),
                (away, away_team, away_goals, home_goals, False),
            ]:
                team_name = team_data.get("name", "Unknown")
                opponent_name = away.get("name") if is_home else home.get("name")
                if not opponent_name:
                    opponent_name = "Unknown"
                venue = "HOME" if is_home else "AWAY"
                team_result = result_str if is_home else f"{away_goals}-{home_goals}"

                # Find all players in our DB for this team
                team_players = db.execute(
                    select(Player).where(Player.current_club == team_name)
                ).scalars().all()

                for player in team_players:
                    # Update team_id if not set
                    if not player.team_id:
                        player.team_id = team_obj.id

                    # Skip if we already have this match for this player
                    existing = db.execute(
                        select(MatchStats.id).where(
                            MatchStats.player_id == player.id,
                            MatchStats.external_match_id == match_id_ext,
                        )
                    ).first()
                    if existing:
                        continue

                    scoring = player_goal_map.get(player.name, {})

                    stat = MatchStats(
                        player_id=player.id,
                        match_id=match_obj.id,
                        external_match_id=match_id_ext,
                        match_date=match_date_val,
                        opponent=opponent_name,
                        competition=competition_name,
                        venue=venue,
                        result=team_result,
                        minutes_played=90,
                        goals=scoring.get("goals", 0),
                        assists=scoring.get("assists", 0),
                    )
                    db.add(stat)
                    created += 1

        log.records_created = created
        _finish_log(db, log)
        db.commit()

        return {
            "status": "completed",
            "matches_fetched": len(matches),
            "records_created": created,
            "competition": competition_name,
        }

    except Exception as e:
        logger.exception("ingest_matches failed for %s", competition_code)
        _finish_log(db, log, "failed", str(e))
        db.commit()
        return {"status": "failed", "error": str(e)}
    finally:
        db.close()


def ingest_scorers(
    competition_code: str,
    season: int | None = None,
) -> dict:
    """
    Fetch top scorers for a competition — this gives us per-player goal/assist data.
    Creates player records if they don't exist, and updates match_stats with scoring data.
    """
    db = SessionLocal()
    log = _start_log(db, f"scorers:{competition_code}")
    try:
        status_code, body = fdc.get_scorers(competition_code, season=season, limit=100)
        _store_raw(db, f"/competitions/{competition_code}/scorers",
                   "scorers", competition_code, status_code, body)

        if status_code != 200:
            _finish_log(db, log, "failed", f"API returned {status_code}")
            db.commit()
            return {"status": "failed", "error": f"API {status_code}"}

        scorers = body.get("scorers", [])
        log.records_fetched = len(scorers)

        competition_name = body.get("competition", {}).get("name", competition_code)
        comp_data = body.get("competition", {})
        _find_or_create_competition(
            db, name=competition_name,
            code=comp_data.get("code") or competition_code,
            external_id=comp_data.get("id"),
        )
        season_info = body.get("season", {})
        created = 0
        updated = 0

        for entry in scorers:
            person = entry.get("player", {})
            team_data = entry.get("team", {})
            team_name = team_data.get("name", "Unknown")

            team_obj = _find_or_create_team(
                db, name=team_name,
                external_id=team_data.get("id"),
                short_name=team_data.get("shortName"),
                crest_url=team_data.get("crest"),
            )
            player = _find_or_create_player(
                db, person, team_name, competition_name, team_obj=team_obj,
            )

            goals = entry.get("goals", 0) or 0
            assists = entry.get("assists", 0) or 0
            penalties = entry.get("penalties", 0) or 0
            played = entry.get("playedMatches", 0) or 0

            # Check if we already have a summary stats record for this player+season
            existing = db.execute(
                select(MatchStats).where(
                    MatchStats.player_id == player.id,
                    MatchStats.competition == competition_name,
                    MatchStats.opponent == "SEASON_SUMMARY",
                )
            ).scalar_one_or_none()

            if existing:
                existing.goals = goals
                existing.assists = assists
                existing.minutes_played = played * 90  # estimate
                updated += 1
            else:
                stats = MatchStats(
                    player_id=player.id,
                    match_date=date.today(),
                    opponent="SEASON_SUMMARY",
                    competition=competition_name,
                    goals=goals,
                    assists=assists,
                    minutes_played=played * 90,
                    rating=0,
                )
                db.add(stats)
                created += 1

        log.records_created = created
        log.records_updated = updated
        _finish_log(db, log)
        db.commit()

        return {
            "status": "completed",
            "scorers_fetched": len(scorers),
            "players_created_or_found": len(scorers),
            "stats_created": created,
            "stats_updated": updated,
            "competition": competition_name,
        }

    except Exception as e:
        logger.exception("ingest_scorers failed for %s", competition_code)
        _finish_log(db, log, "failed", str(e))
        db.commit()
        return {"status": "failed", "error": str(e)}
    finally:
        db.close()


def ingest_team_squad(team_id: int) -> dict:
    """
    Fetch a team's squad and create player records for each member.
    Useful for populating the player database with full squads.
    """
    db = SessionLocal()
    log = _start_log(db, f"team_squad:{team_id}")
    try:
        status_code, body = fdc.get_team(team_id)
        _store_raw(db, f"/teams/{team_id}", "team", str(team_id), status_code, body)

        if status_code != 200:
            _finish_log(db, log, "failed", f"API returned {status_code}")
            db.commit()
            return {"status": "failed", "error": f"API {status_code}"}

        team_name = body.get("name", "Unknown")
        team_obj = _find_or_create_team(
            db, name=team_name, external_id=team_id,
            short_name=body.get("shortName"),
            country=body.get("area", {}).get("name"),
            crest_url=body.get("crest"),
        )

        competition_names = [
            c.get("name", "") for c in body.get("runningCompetitions", [])
        ]
        league = competition_names[0] if competition_names else ""

        # Create competition entities from running competitions
        for comp in body.get("runningCompetitions", []):
            _find_or_create_competition(
                db, name=comp.get("name", ""),
                code=comp.get("code"),
                external_id=comp.get("id"),
            )

        squad = body.get("squad", [])
        log.records_fetched = len(squad)
        created = 0

        for person in squad:
            role = person.get("role", "")
            if role and role != "PLAYER":
                continue

            name = person.get("name", "Unknown")
            existing = db.execute(
                select(Player).where(
                    Player.name == name,
                    Player.current_club == team_name,
                )
            ).scalar_one_or_none()

            if existing:
                if not existing.team_id:
                    existing.team_id = team_obj.id
                continue

            nationality = person.get("nationality", "Unknown")
            position = _map_position(person.get("position"))
            dob = person.get("dateOfBirth")
            age = _calc_age(dob) if dob else 0

            player = Player(
                name=name,
                age=age,
                nationality=nationality,
                position=position,
                current_club=team_name,
                league=league,
                team_id=team_obj.id,
                is_tracked=False,
            )
            db.add(player)
            created += 1

        log.records_created = created
        _finish_log(db, log)
        db.commit()

        return {
            "status": "completed",
            "team": team_name,
            "squad_size": len(squad),
            "players_created": created,
        }

    except Exception as e:
        logger.exception("ingest_team_squad failed for team %s", team_id)
        _finish_log(db, log, "failed", str(e))
        db.commit()
        return {"status": "failed", "error": str(e)}
    finally:
        db.close()


def ingest_full_competition(competition_code: str) -> dict:
    """
    Run a full ingestion cycle for a competition:
    1. Fetch recent finished matches
    2. Fetch top scorers (creates players + stats)
    """
    results = {}
    results["matches"] = ingest_matches(competition_code)
    results["scorers"] = ingest_scorers(competition_code)
    return results


def get_ingestion_logs(
    db: Session,
    page: int = 1,
    size: int = 20,
    status: str | None = None,
    job_type: str | None = None,
) -> tuple[list[IngestionLog], int]:
    q = select(IngestionLog)
    if status:
        q = q.where(IngestionLog.status == status)
    if job_type:
        q = q.where(IngestionLog.job_type.ilike(f"%{job_type}%"))

    from sqlalchemy import func as sa_func
    count_q = select(sa_func.count()).select_from(q.subquery())
    total = db.execute(count_q).scalar() or 0

    rows = (
        db.execute(
            q.order_by(IngestionLog.started_at.desc())
            .offset((page - 1) * size)
            .limit(size)
        )
        .scalars()
        .all()
    )
    return list(rows), total
