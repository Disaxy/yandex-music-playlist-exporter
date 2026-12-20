from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol

if TYPE_CHECKING:
    from playlist_exporter.schemas import PlaylistSchema


class PlaylistSource(Protocol):
    source_name: str
    playlist_url: str

    async def connect(self) -> None: ...

    async def load_remote_playlist(self) -> None: ...

    @property
    def title(self) -> str: ...

    @property
    def track_total(self) -> int: ...

    async def build_playlist_schema(self, progress: Any, task: Any) -> PlaylistSchema: ...
