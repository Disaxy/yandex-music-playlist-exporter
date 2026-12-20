from __future__ import annotations

from typing import TYPE_CHECKING

from yandex_music import ClientAsync
from yandex_music.exceptions import NotFoundError

if TYPE_CHECKING:
    from typing import Any

    from playlist_exporter.playlist_url import PlaylistUrl


async def get_client(token: str | None) -> ClientAsync:
    return await ClientAsync(token).init() if token else await ClientAsync().init()


async def get_playlist(client: ClientAsync, playlist_url: PlaylistUrl) -> Any:
    if playlist_url.playlist_uuid:
        try:
            return await client.playlist(playlist_url.playlist_uuid)
        except NotFoundError:
            if not playlist_url.playlist_uuid.startswith("lk."):
                raise

            return await client.playlist(playlist_url.playlist_uuid.removeprefix("lk."))

    if playlist_url.playlist_id is None:
        msg = "Не удалось определить идентификатор плейлиста"
        raise ValueError(msg)

    return await client.users_playlists(kind=playlist_url.playlist_id, user_id=playlist_url.user_id)
