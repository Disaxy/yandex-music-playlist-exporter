from __future__ import annotations

from typing import TYPE_CHECKING

import typer
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
from rich.table import Table

from playlist_exporter.repositories.music_repository import MusicRepository
from playlist_exporter.sources import YandexMusicPlaylistSource
from playlist_exporter.ui import console

if TYPE_CHECKING:
    from playlist_exporter.schemas import ImportStatsSchema


async def import_playlist_use_case(
    playlist_url: str | None,
    database_url: str,
    token: str | None,
) -> ImportStatsSchema:
    if not playlist_url:
        raise typer.BadParameter("Заполни PLAYLIST_URL в .env или передай --playlist-url")

    console.print(Panel.fit("[bold cyan]Yandex Music Playlist Exporter[/bold cyan]"))
    console.print(f"[dim]PLAYLIST_URL:[/dim] {playlist_url}")
    console.print(f"[dim]DATABASE_URL:[/dim] {database_url}")
    console.print(f"[dim]TOKEN:[/dim] {'задан' if token else 'не задан'}")

    source = YandexMusicPlaylistSource(playlist_url=playlist_url, token=token)

    with console.status(
        "[bold cyan]Инициализирую клиент Яндекс Музыки...[/bold cyan]",
        spinner="dots",
    ):
        await source.connect()

    with console.status("[bold cyan]Загружаю плейлист...[/bold cyan]", spinner="dots"):
        try:
            await source.load_remote_playlist()
        except ValueError as error:
            raise typer.BadParameter(str(error)) from error

    table = Table.grid(padding=(0, 1))
    table.add_column(style="cyan", no_wrap=True)
    table.add_column()
    table.add_row("Источник", source.source_name)
    table.add_row("Плейлист", source.title)
    table.add_row("Треков", str(source.track_total))
    console.print(Panel(table, title="[green]Плейлист загружен[/green]", border_style="green"))

    progress = Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
    )

    with progress:
        task = progress.add_task("Готовлю треки для БД...", total=source.track_total)
        playlist_schema = await source.build_playlist_schema(progress, task)

    repository = MusicRepository(database_url)
    with console.status("[bold cyan]Сохраняю треки в SQLite...[/bold cyan]", spinner="dots"):
        stats = await repository.import_playlist(playlist_schema)

    console.print(
        Panel(
            f"[bold green]Плейлист:[/bold green] {stats.playlist_title}\n"
            f"[bold green]Треков в плейлисте:[/bold green] {stats.total_items}\n"
            f"[bold green]Новых треков:[/bold green] {stats.inserted_tracks}\n"
            f"[bold green]Уже были в БД:[/bold green] {stats.existing_tracks}\n"
            f"[bold green]База:[/bold green] {database_url}",
            title="[green]Готово[/green]",
            border_style="green",
        )
    )
    return stats
