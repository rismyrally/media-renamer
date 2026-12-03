import os
import shutil
from pathlib import Path

from core.logger import get_logger
from core.utils import is_video_file

logger = get_logger(__name__)

SUBTITLE_EXTENSIONS = {".srt", ".ass", ".ssa", ".vtt", ".sub", ".idx", ".smi", ".sup"}


def organize_subtitles(
    source_video, target_video, filenames, dry_run, move_files=True, *, rename_in_place=False
):
    source_video = Path(source_video)
    target_video = Path(target_video)
    video_stems = [
        Path(name).stem.casefold() for name in filenames if is_video_file(name)
    ]
    video_stem = source_video.stem.casefold()
    sidecars = []
    matches = []
    for name in sorted(filenames):
        subtitle = source_video.with_name(name)
        if subtitle.suffix.lower() not in SUBTITLE_EXTENSIONS or not subtitle.is_file():
            continue
        sidecars.append(subtitle)
        stem = subtitle.stem.casefold()
        owners = [candidate for candidate in video_stems
                  if stem == candidate or stem.startswith(candidate + ".")]
        if owners and max(owners, key=len) == video_stem:
            matches.append(subtitle)

    if not matches and len(video_stems) == 1 and len(sidecars) == 1:
        matches = sidecars
        logger.debug("🔎 using the only subtitle in the folder for %s: %s", source_video, sidecars[0])

    if not matches:
        logger.warning("⚠️ no matching subtitle found for: %s", source_video)
        return

    action = "renaming" if rename_in_place else "moving" if move_files else "copying"
    dry_run_prefix = "[DRY RUN] " if dry_run else ""
    for subtitle in matches:
        destination = target_video.with_suffix(subtitle.suffix)
        if subtitle == destination:
            logger.info("ℹ️ subtitle already named: %s", subtitle)
            continue
        if sum(match.suffix.lower() == subtitle.suffix.lower() for match in matches) > 1:
            logger.warning("⚠️ skipping subtitle (multiple matches for %s): %s", subtitle.suffix, subtitle)
            continue
        if os.path.lexists(destination):
            logger.warning("❌ skipping subtitle (destination already exists): %s → %s", subtitle, destination)
            continue

        logger.info("🔄 %s%s subtitle: %s → %s", dry_run_prefix, action, subtitle, destination)
        if dry_run:
            continue
        try:
            if rename_in_place:
                subtitle.rename(destination)
            elif move_files:
                shutil.move(subtitle, destination)
            else:
                shutil.copy2(subtitle, destination)
        except OSError as exc:
            logger.error("💥 error %s subtitle: %s → %s (%s)", action, subtitle, destination, exc)
            logger.debug("Subtitle operation traceback", exc_info=True)
            raise
