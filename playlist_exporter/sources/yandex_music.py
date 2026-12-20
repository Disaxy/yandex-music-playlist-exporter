from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from playlist_exporter.playlist_url import parse_playlist_url
from playlist_exporter.schemas import PlaylistSchema, build_playlist_schema
from playlist_exporter.yandex_api import get_client, get_playlist

if TYPE_CHECKING:
    from yandex_music import ClientAsync


def batched(items: list[Any], size: int) -> list[list[Any]]:
    return [items[index : index + size] for index in range(0, len(items), size)]


@dataclass
class YandexMusicPlaylistSource:
    playlist_url: str
    token: str | None
    source_name: str = "Yandex Music"
    client: ClientAsync | None = field(default=None, init=False)
    playlist: Any | None = field(default=None, init=False)

    async def connect(self) -> None:
        self.client = await get_client(self.token)

    async def load_remote_playlist(self) -> None:
        if self.client is None:
            msg = "Источник не подключён"
            raise RuntimeError(msg)

        parsed_playlist_url = parse_playlist_url(self.playlist_url)
        self.playlist = await get_playlist(self.client, parsed_playlist_url)

    @property
    def title(self) -> str:
        if self.playlist is None:
            return "<без названия>"

        return self.playlist.title or "<без названия>"

    @property
    def track_total(self) -> int:
        if self.playlist is None:
            return 0

        return len(self.playlist.tracks or [])

    async def build_playlist_schema(self, progress: Any, task: Any) -> PlaylistSchema:
        if self.client is None or self.playlist is None:
            msg = "Плейлист ещё не загружен"
            raise RuntimeError(msg)

        track_items = self.playlist.tracks or []
        track_pairs = await collect_track_pairs(self.client, track_items, progress, task)
        return build_playlist_schema(self.playlist, self.playlist_url, track_pairs)


async def collect_track_pairs(
    client: ClientAsync,
    track_items: list[Any],
    progress: Any,
    task: Any,
) -> list[tuple[Any, Any]]:
    track_pairs: list[tuple[Any, Any] | None] = [None] * len(track_items)
    missing_tracks: list[tuple[int, str]] = []

    for index, item in enumerate(track_items):
        if item.track is not None:
            track_pairs[index] = (item, item.track)
            progress.advance(task)
            continue

        missing_tracks.append((index, item.track_id))

    if missing_tracks:
        progress.update(task, description="Догружаю недостающие треки пачками...")

    for chunk in batched(missing_tracks, 50):
        track_ids = [track_id for _, track_id in chunk]
        tracks = await client.tracks(track_ids) or []

        for (index, _), track in zip(chunk, tracks, strict=False):
            track_pairs[index] = (track_items[index], track)

        progress.advance(task, len(chunk))

    return [track_pair for track_pair in track_pairs if track_pair is not None]
