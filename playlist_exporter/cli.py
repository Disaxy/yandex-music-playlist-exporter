from pathlib import Path
from typing import Annotated

import typer
from rich.table import Table

from playlist_exporter.repositories.music_repository import MusicRepository
from playlist_exporter.settings import get_settings
from playlist_exporter.ui import console, run_async_cli, run_cli
from playlist_exporter.use_cases.auth import auth_use_case, check_token_use_case
from playlist_exporter.use_cases.dump_tracks import dump_tracks_use_case
from playlist_exporter.use_cases.export_navidrome import export_navidrome
from playlist_exporter.use_cases.import_playlist import import_playlist_use_case
from playlist_exporter.use_cases.settings import (
    init_env_use_case,
    save_playlist_url_use_case,
    show_config_use_case,
)

settings = get_settings()

app = typer.Typer(
    context_settings={"help_option_names": ["-h", "--help"]},
    help="Экспорт плейлистов Яндекс Музыки и управление токеном.",
    pretty_exceptions_show_locals=False,
)

TokenOption = Annotated[
    str | None,
    typer.Option(
        "--token",
        envvar="YANDEX_MUSIC_TOKEN",
        help="OAuth-токен Яндекс Музыки. По умолчанию берётся из .env.",
    ),
]

PlaylistUrlOption = Annotated[
    str | None,
    typer.Option(
        "--playlist-url",
        envvar="PLAYLIST_URL",
        help="Ссылка на плейлист Яндекс Музыки.",
    ),
]

OutputFileOption = Annotated[
    str | None,
    typer.Option(
        "--output-file",
        envvar="OUTPUT_FILE",
        help="Файл для сохранения списка треков.",
    ),
]

DatabaseUrlOption = Annotated[
    str | None,
    typer.Option(
        "--database-url",
        envvar="DATABASE_URL",
        help="URL базы данных SQLAlchemy.",
    ),
]


async def show_database_stats(database_url: str) -> None:
    stats = await MusicRepository(database_url).read_database_stats()

    summary = Table(title="Статистика БД", show_header=True, header_style="bold cyan")
    summary.add_column("Метрика")
    summary.add_column("Значение", justify="right")
    summary.add_row("Плейлистов", str(stats.playlists))
    summary.add_row("Связей плейлист-трек", str(stats.playlist_tracks))
    summary.add_row("Треков", str(stats.tracks))
    summary.add_row("Артистов", str(stats.artists))
    summary.add_row("Связей трек-артист", str(stats.track_artists))
    summary.add_row("Альбомов", str(stats.albums))
    console.print(summary)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        run_async_cli(
            lambda: import_playlist_use_case(
                playlist_url=settings.yandex.playlist_url,
                database_url=settings.database.url,
                token=settings.yandex.music_token,
            )
        )


@app.command("export")
def export_command(
    playlist_url: PlaylistUrlOption = None,
    database_url: DatabaseUrlOption = None,
    token: TokenOption = None,
) -> None:
    """Загрузить плейлист из Яндекс Музыки и сохранить треки в SQLite."""
    run_async_cli(
        lambda: import_playlist_use_case(
            playlist_url or settings.yandex.playlist_url,
            database_url or settings.database.url,
            token or settings.yandex.music_token,
        )
    )


@app.command("dump")
def dump_command(
    file_format: Annotated[
        str,
        typer.Option("--format", "-f", help="Формат выгрузки: txt или csv."),
    ] = "txt",
    output_file: OutputFileOption = None,
    database_url: DatabaseUrlOption = None,
) -> None:
    """Выгрузить сохранённые в SQLite треки в txt или csv."""
    default_output_file = "tracks.csv" if file_format == "csv" else settings.output.output_file
    run_async_cli(
        lambda: dump_tracks_use_case(
            database_url or settings.database.url,
            output_file or default_output_file,
            "csv" if file_format == "csv" else "txt",
        )
    )


@app.command("navidrome")
def navidrome_command(
    csv_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    music_dir: Annotated[Path, typer.Option("--music-dir", exists=True, file_okay=False)],
    output: Annotated[Path, typer.Option("--output", dir_okay=False)],
    report: Annotated[Path, typer.Option("--report", dir_okay=False)],
) -> None:
    """Сопоставить строки CSV с тегами локальных файлов и записать M3U8 и отчёт."""
    try:
        matched = export_navidrome(csv_file, music_dir, output, report)
    except (OSError, ValueError) as error:
        raise typer.BadParameter(str(error)) from error
    console.print(f"Добавлено в плейлист: {matched}. Подробности в отчёте.")


@app.command("stats")
def stats_command(database_url: DatabaseUrlOption = None) -> None:
    """Показать статистику SQLite: треки, артисты, ссылки и провайдеры."""
    run_async_cli(lambda: show_database_stats(database_url or settings.database.url))


@app.command("txt")
def txt_command(
    output_file: OutputFileOption = None,
    database_url: DatabaseUrlOption = None,
) -> None:
    """Выгрузить сохранённые треки из SQLite в txt."""
    run_async_cli(
        lambda: dump_tracks_use_case(
            database_url or settings.database.url,
            output_file or settings.output.output_file,
            "txt",
        )
    )


@app.command("csv")
def csv_command(
    output_file: OutputFileOption = None,
    database_url: DatabaseUrlOption = None,
) -> None:
    """Выгрузить сохранённые треки из SQLite в csv."""
    run_async_cli(
        lambda: dump_tracks_use_case(
            database_url or settings.database.url,
            output_file or "tracks.csv",
            "csv",
        )
    )


@app.command("playlist")
def playlist_command(
    url: Annotated[
        str | None,
        typer.Argument(help="Ссылка на плейлист. Если не передать, CLI спросит её интерактивно."),
    ] = None,
) -> None:
    """Сохранить PLAYLIST_URL в .env без ручного редактирования файла."""
    run_cli(lambda: save_playlist_url_use_case(url))


@app.command()
def auth(
    save: Annotated[
        bool,
        typer.Option("--save/--no-save", help="Сохранить access_token в .env."),
    ] = True,
    show: Annotated[
        bool,
        typer.Option("--show/--hide", help="Показать полный access_token в выводе."),
    ] = False,
) -> None:
    """Получить токен через OAuth Device Flow."""
    run_async_cli(lambda: auth_use_case(save=save, show=show))


@app.command("check-token")
def check_token(token: TokenOption = None) -> None:
    """Проверить, что токен принимается API Яндекс Музыки."""

    run_async_cli(lambda: check_token_use_case(token or settings.yandex.music_token))


@app.command("init-env")
def init_env(
    force: Annotated[
        bool,
        typer.Option("--force", help="Перезаписать существующий .env."),
    ] = False,
) -> None:
    """Создать .env из .env.example."""
    run_cli(lambda: init_env_use_case(force=force))


@app.command()
def config() -> None:
    """Показать текущие настройки без раскрытия токена."""
    show_config_use_case(settings)
