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

    if not matches:
        logger.warning("No matching subtitle file found for %s", source_video)
        return

    action = "Renaming" if rename_in_place else "Moving" if move_files else "Copying"
    dry_run_prefix = "[DRY RUN] " if dry_run else ""
    for subtitle in matches:
        destination = target_video.with_suffix(subtitle.suffix)
        if subtitle == destination:
            logger.info("Subtitle already named: %s", subtitle)
            continue
        if sum(match.suffix.lower() == subtitle.suffix.lower() for match in matches) > 1:
            logger.warning("Skipping subtitle %s because multiple subtitles share its extension", subtitle)
            continue
        if os.path.lexists(destination):
            logger.warning("Skipping subtitle %s because destination exists: %s", subtitle, destination)
            continue

        logger.info("%s%s subtitle %s -> %s", dry_run_prefix, action, subtitle, destination)
        if dry_run:
            continue
        if rename_in_place:
            subtitle.rename(destination)
        elif move_files:
            shutil.move(subtitle, destination)
        else:
            shutil.copy2(subtitle, destination)
