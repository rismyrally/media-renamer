import tmdbsimple as tmdb

from core.logger import get_logger

logger = get_logger(__name__)

class TMDBClient:

    def __init__(self, api_key: str):
        tmdb.API_KEY = api_key

    def get_show_details(self, show_id: int):
        try:
            logger.info("🔍 fetching TMDB show metadata (ID %s)", show_id)
            show = tmdb.TV(show_id)
            details = show.info()
            if details:
                logger.info(
                    "🎬 fetched TMDB metadata for: %s [%s]",
                    details.get("name") or show_id, (details.get("first_air_date") or "")[:4] or "unknown year",
                )
            return details
        except Exception as e:
            logger.error("💥 failed to fetch TMDB show metadata (ID %s): %s", show_id, e)
            logger.debug("TMDB show metadata traceback", exc_info=True)
            return None

    def build_episode_map(self, show_id: int):
        season_number = None
        try:
            show_data = self.get_show_details(show_id)
            if not show_data:
                logger.warning("⚠️ skipping TMDB episode lookup (no show metadata, ID %s)", show_id)
                return {}

            logger.info("🔍 fetching TMDB episode metadata (show ID %s)", show_id)
            episode_map = {}
            for season in show_data.get("seasons", []):
                season_number = season["season_number"]
                logger.info("📺 fetching TMDB episodes for season %s (show ID %s)", season_number, show_id)
                season_details = tmdb.TV_Seasons(show_id, season_number).info()
                if not season_details:
                    logger.warning("⚠️ no TMDB metadata for season %s (show ID %s)", season_number, show_id)
                    continue

                for episode in season_details.get("episodes", []):
                    episode_number = episode["episode_number"]
                    episode_map[(season_number, episode_number)] = {
                        "season_number": season_number,
                        "episode_number": episode_number,
                        "episode_name": episode["name"],
                        "season_name": season.get("name", f"Season {season_number}"),
                    }
            logger.info("📋 loaded TMDB metadata for %d episode(s) (show ID %s)", len(episode_map), show_id)
            return episode_map
        except Exception as e:
            logger.error("💥 failed to build TMDB episode map (show ID %s, season %s): %s",
                         show_id, season_number, e)
            logger.debug("TMDB episode map traceback", exc_info=True)
            return {}
