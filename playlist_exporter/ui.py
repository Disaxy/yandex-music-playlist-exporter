from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

import typer
from rich.console import Console
from rich.panel import Panel
from sqlalchemy.exc import SQLAlchemyError
from yandex_music.exceptions import NetworkError, NotFoundError, UnauthorizedError, YandexMusicError

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine
    from typing import Any

console = Console()


def render_error(title: str, message: str, hint: str | None = None) -> None:
    text = f"[bold red]{message}[/bold red]"
    if hint:
        text = f"{text}\n\n[cyan]{hint}[/cyan]"

    console.print(Panel(text, title=f"[red]{title}[/red]", border_style="red"))


def get_database_error_hint(error: SQLAlchemyError) -> str:
    message = str(error)
    if "no such column: tracks.downloaded_at" in message:
        return (
            "В БД не применена миграция для статуса скачивания. Если это старая "
            "playlist.sqlite3, сначала сделай резервную копию, затем выполни:\n"
            "uv run alembic stamp 20260804_0001\n"
            "uv run alembic upgrade head"
        )

    if "no such column: track_download_links.downloaded_at" in message:
        return (
            "В БД не применена миграция для статуса скачанных ссылок: uv run alembic upgrade head"
        )

    return (
        "Проверь DATABASE_URL и права на файл SQLite. "
        "Локальная БД не должна запускаться параллельно."
    )


def handle_cli_error(error: Exception) -> None:
    if isinstance(error, typer.BadParameter):
        render_error("Ошибка настроек", str(error))
    elif isinstance(error, UnauthorizedError):
        render_error(
            "Токен не принят",
            "Яндекс Музыка не приняла текущий токен.",
            "Обнови токен командой: just auth",
        )
    elif isinstance(error, NotFoundError):
        render_error(
            "Плейлист не найден",
            "API Яндекс Музыки не нашёл плейлист по указанной ссылке.",
            "Проверь PLAYLIST_URL и, если плейлист приватный, получи токен через: just auth",
        )
    elif isinstance(error, NetworkError):
        message = str(error)
        hint = (
            "Попробуй повторить позже. Если это приватный плейлист, проверь токен: just check-token"
        )
        if "429" in message or "Concurrency limit" in message:
            hint = (
                "Яндекс Музыка ограничила частоту запросов. "
                "Экспорт теперь избегает лишних запросов, но если лимит уже сработал, "
                "подожди пару минут и повтори."
            )

        render_error("Сетевая ошибка", message, hint)
    elif isinstance(error, YandexMusicError):
        render_error("Ошибка Яндекс Музыки", str(error))
    elif isinstance(error, SQLAlchemyError):
        render_error(
            "Ошибка БД",
            str(error),
            get_database_error_hint(error),
        )
    else:
        render_error("Неожиданная ошибка", str(error))


def run_cli(action: Any) -> None:
    try:
        action()
    except Exception as error:
        handle_cli_error(error)
        raise typer.Exit(1) from error


def run_async_cli(action: Callable[[], Coroutine[Any, Any, Any]]) -> None:
    try:
        asyncio.run(action())
    except Exception as error:
        handle_cli_error(error)
        raise typer.Exit(1) from error
