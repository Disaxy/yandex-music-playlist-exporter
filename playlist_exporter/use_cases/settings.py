from __future__ import annotations

from typing import TYPE_CHECKING

import typer

from playlist_exporter.playlist_url import parse_playlist_url
from playlist_exporter.settings import create_env_file, save_env_value
from playlist_exporter.ui import console

if TYPE_CHECKING:
    from playlist_exporter.settings import Settings


def save_playlist_url_use_case(url: str | None) -> None:
    playlist_url = url or typer.prompt("Вставь ссылку на плейлист")

    try:
        parse_playlist_url(playlist_url)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error

    save_env_value("PLAYLIST_URL", playlist_url)
    console.print("[green]PLAYLIST_URL сохранён в .env[/green]")
    console.print(f"[dim]{playlist_url}[/dim]")


def init_env_use_case(force: bool) -> None:
    created = create_env_file(force=force)
    if not created:
        console.print(
            "[yellow].env уже существует. Используй --force, чтобы перезаписать его.[/yellow]"
        )
        return

    console.print("[green]Создан .env из .env.example[/green]")


def show_config_use_case(settings: Settings) -> None:
    console.print(f"[cyan]PLAYLIST_URL:[/cyan] {settings.yandex.playlist_url or '<не задан>'}")
    console.print(f"[cyan]DATABASE_URL:[/cyan] {settings.database.url}")
    console.print(f"[cyan]OUTPUT_FILE:[/cyan] {settings.output.output_file}")
    token_status = "<задан>" if settings.yandex.music_token else "<не задан>"
    console.print(f"[cyan]YANDEX_MUSIC_TOKEN:[/cyan] {token_status}")
