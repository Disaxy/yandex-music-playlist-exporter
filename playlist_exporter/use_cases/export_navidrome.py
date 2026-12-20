import csv
import os
import unicodedata
from collections import defaultdict
from pathlib import Path

import orjson
from mutagen import File, MutagenError


def match_key(artists: str, title: str) -> tuple[str, str]:
    return normalize(artists), normalize(title)


def normalize(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def export_navidrome(csv_file: Path, music_dir: Path, output: Path, report: Path) -> int:
    music_dir = music_dir.resolve()
    output = output.resolve()
    report = report.resolve()
    if len({csv_file.resolve(), output, report}) != 3:
        raise ValueError("CSV, M3U и отчёт должны быть разными файлами")
    if output.suffix.lower() not in {".m3u", ".m3u8"} or report.suffix.lower() != ".json":
        raise ValueError("Укажите расширения .m3u или .m3u8 для плейлиста и .json для отчёта")
    if not output.is_relative_to(music_dir):
        raise ValueError("Файл плейлиста должен находиться внутри каталога музыки")

    with csv_file.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        columns = {name.casefold(): name for name in reader.fieldnames or []}
        artist_column = columns.get("artists") or columns.get("artist")
        title_column = columns.get("title")
        if artist_column is None or title_column is None:
            raise ValueError("CSV должен содержать столбцы artists (или artist) и title")
        tracks = [(row.get(artist_column) or "", row.get(title_column) or "") for row in reader]

    index: dict[tuple[str, str], list[Path]] = defaultdict(list)
    unreadable: list[str] = []
    for path in sorted(music_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {
            ".mp3",
            ".flac",
            ".ogg",
            ".opus",
            ".m4a",
            ".mp4",
            ".ape",
            ".wv",
        }:
            continue
        relative = path.relative_to(music_dir).as_posix()
        if (
            not path.resolve().is_relative_to(music_dir)
            or "\n" in relative
            or "\r" in relative
            or "\\" in relative
        ):
            unreadable.append(relative)
            continue
        try:
            audio = File(path, easy=True)
            artists = audio.get("artist", []) if audio is not None else []
            titles = audio.get("title", []) if audio is not None else []
        except (MutagenError, OSError, ValueError):
            unreadable.append(relative)
            continue
        if artists and titles:
            key = match_key(", ".join(artists), titles[0])
            if all(key):
                index[key].append(path)
                continue
        unreadable.append(relative)

    lines = ["#EXTM3U"]
    issues = []
    for position, (artists, title) in enumerate(tracks, start=1):
        candidates = index.get(match_key(artists, title), [])
        if len(candidates) == 1:
            relative = Path(os.path.relpath(candidates[0], output.parent)).as_posix()
            lines.append(f"./{relative}" if relative.startswith("#") else relative)
        else:
            issues.append(
                {
                    "position": position,
                    "artists": artists,
                    "title": title,
                    "status": "ambiguous" if candidates else "missing",
                    "candidates": [path.relative_to(music_dir).as_posix() for path in candidates],
                }
            )

    matched = len(lines) - 1
    report.write_bytes(
        orjson.dumps(
            {"total": len(tracks), "matched": matched, "issues": issues, "unreadable": unreadable},
            option=orjson.OPT_INDENT_2 | orjson.OPT_APPEND_NEWLINE,
        )
    )
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return matched
