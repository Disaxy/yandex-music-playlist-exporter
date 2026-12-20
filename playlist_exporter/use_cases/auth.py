from __future__ import annotations

from typing import TYPE_CHECKING

import typer
from rich.panel import Panel
from yandex_music import ClientAsync

from playlist_exporter.settings import save_env_value
from playlist_exporter.ui import console
from playlist_exporter.yandex_api import get_client

if TYPE_CHECKING:
    from typing import Any


async def show_device_code(code: Any) -> None:
    console.print(
        Panel(
            f"Открой [bold cyan]{code.verification_url}[/bold cyan]\n"
            f"Введи код: [bold green]{code.user_code}[/bold green]",
            title="[cyan]Авторизация Яндекс[/cyan]",
            border_style="cyan",
        )
    )


async def auth_use_case(save: bool, show: bool) -> None:
    with console.status(
        "[bold cyan]Жду подтверждения входа в браузере...[/bold cyan]", spinner="dots"
    ):
        token = await ClientAsync().device_auth(on_code=show_device_code)

    if save:
        save_env_value("YANDEX_MUSIC_TOKEN", token.access_token)
        console.print("[green]Токен сохранён в .env как YANDEX_MUSIC_TOKEN[/green]")

    if show:
        console.print(f"[cyan]access_token:[/cyan] {token.access_token}")
        console.print(f"[cyan]refresh_token:[/cyan] {token.refresh_token}")
        console.print(f"[cyan]expires_in:[/cyan] {token.expires_in}")
    else:
        console.print(
            "[green]Токен получен.[/green] "
            "Полный токен скрыт; используй [cyan]--show[/cyan], если нужно вывести его."
        )


async def check_token_use_case(token: str | None) -> None:
    if not token:
        raise typer.BadParameter("Передай --token или заполни YANDEX_MUSIC_TOKEN в .env")

    with console.status("[bold cyan]Проверяю токен...[/bold cyan]", spinner="dots"):
        await get_client(token)

    console.print("[green]Токен валидный[/green]")
