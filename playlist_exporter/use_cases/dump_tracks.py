from __future__ import annotations

import csv
from pathlib import Path
from typing import TYPE_CHECKING

import typer
from rich.panel import Panel

from playlist_exporter.repositories.music_repository import MusicRepository
from playlist_exporter.ui import console

if TYPE_CHECKING:
    from typing import Literal


async def dump_tracks_use_case(
    database_url: str,
    output_file: str,
    file_format: Literal["txt", "csv"],
) -> int:
    if file_format not in {"txt", "csv"}:
        raise typer.BadParameter("Формат должен быть txt или csv")

    repository = MusicRepository(database_url)
    with console.status("[bold cyan]Читаю треки из SQLite...[/bold cyan]", spinner="dots"):
        tracks = await repository.read_tracks()

    output_path = Path(output_file)
    if file_format == "txt":
        lines = [f"{track.artists} - {track.title}" for track in tracks]
        output_path.write_text("\n".join(lines), encoding="utf-8")
    else:
        with output_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["track_key", "artists", "title", "album", "duration_ms", "added_at"])
            for track in tracks:
                writer.writerow(
                    [
                        track.track_key,
                        track.artists,
                        track.title,
                        track.album,
                        track.duration_ms,
                        track.added_at,
                    ]
                )

    console.print(
        Panel(
            f"[bold green]Выгружено треков:[/bold green] {len(tracks)}\n"
            f"[bold green]Файл:[/bold green] {output_file}",
            title="[green]Экспорт из БД готов[/green]",
            border_style="green",
        )
    )
    return len(tracks)
