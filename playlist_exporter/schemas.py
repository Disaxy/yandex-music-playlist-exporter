from __future__ import annotations

from typing import Any

import orjson
from pydantic import BaseModel, ConfigDict, Field


class ArtistSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    artist_id: str
    name: str
    raw: dict[str, Any] = Field(default_factory=dict)


class TrackSchema(BaseModel):
    model_config = ConfigDict(extra="allow")

    track_key: str
    track_id: str | None = None
    album_id: str | None = None
    album_title: str | None = None
    title: str
    version: str | None = None
    duration_ms: int | None = None
    available: bool | None = None
    explicit: bool | None = None
    artists: list[ArtistSchema] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict)


class PlaylistTrackSchema(BaseModel):
    position: int
    added_at: str | None = None
    track_short_raw: dict[str, Any] = Field(default_factory=dict)
    track: TrackSchema


class PlaylistSchema(BaseModel):
    playlist_key: str
    source_url: str
    title: str | None = None
    uid: str | None = None
    kind: str | None = None
    playlist_uuid: str | None = None
    track_count: int | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
    tracks: list[PlaylistTrackSchema] = Field(default_factory=list)


class ImportStatsSchema(BaseModel):
    playlist_title: str
    total_items: int
    inserted_tracks: int
    existing_tracks: int
    playlist_links: int


class DatabaseStatsSchema(BaseModel):
    playlists: int
    playlist_tracks: int
    tracks: int
    artists: int
    track_artists: int
    albums: int


class TrackExportSchema(BaseModel):
    track_key: str
    title: str
    artists: str
    album: str | None = None
    duration_ms: int | None = None
    added_at: str | None = None


def object_raw(data: Any) -> dict[str, Any]:
    if hasattr(data, "to_dict"):
        raw = data.to_dict()
        if not isinstance(raw, dict):
            return {}

        return orjson.loads(orjson.dumps(raw, default=str))

    return {}


def as_text(value: Any) -> str | None:
    if value is None:
        return None

    return str(value)


def get_playlist_key(playlist: Any, source_url: str) -> str:
    playlist_uuid = getattr(playlist, "playlist_uuid", None)
    if playlist_uuid:
        return f"uuid:{playlist_uuid}"

    uid = getattr(playlist, "uid", None)
    kind = getattr(playlist, "kind", None)
    if uid is not None and kind is not None:
        return f"{uid}:{kind}"

    return f"url:{source_url}"


def get_track_key(track: Any, fallback: str) -> str:
    track_id = getattr(track, "id", None)
    albums = getattr(track, "albums", None) or []
    album_id = getattr(albums[0], "id", None) if albums else None
    if track_id and album_id:
        return f"{track_id}:{album_id}"

    return fallback


def get_album_id(track: Any, item: Any) -> str | None:
    albums = getattr(track, "albums", None) or []
    album_id = getattr(albums[0], "id", None) if albums else getattr(item, "album_id", None)
    return as_text(album_id)


def get_album_title(track: Any) -> str | None:
    albums = getattr(track, "albums", None) or []
    if not albums:
        return None

    return getattr(albums[0], "title", None)


def get_artist_id(artist: Any) -> str:
    artist_id = getattr(artist, "id", None)
    if artist_id is not None:
        return str(artist_id)

    return f"name:{getattr(artist, 'name', '<unknown>')}"


def build_artist_schema(artist: Any) -> ArtistSchema:
    return ArtistSchema(
        artist_id=get_artist_id(artist),
        name=getattr(artist, "name", None) or "<unknown>",
        raw=object_raw(artist),
    )


def build_track_schema(item: Any, track: Any) -> TrackSchema:
    track_key = get_track_key(track, fallback=str(item.track_id))
    return TrackSchema(
        track_key=track_key,
        track_id=as_text(getattr(track, "id", None)),
        album_id=get_album_id(track, item),
        album_title=get_album_title(track),
        title=getattr(track, "title", None) or "<без названия>",
        version=getattr(track, "version", None),
        duration_ms=getattr(track, "duration_ms", None),
        available=getattr(track, "available", None),
        explicit=getattr(track, "explicit", None),
        artists=[build_artist_schema(artist) for artist in getattr(track, "artists", []) or []],
        raw=object_raw(track),
    )


def build_playlist_schema(
    playlist: Any,
    source_url: str,
    track_pairs: list[tuple[Any, Any]],
) -> PlaylistSchema:
    return PlaylistSchema(
        playlist_key=get_playlist_key(playlist, source_url),
        source_url=source_url,
        title=getattr(playlist, "title", None),
        uid=as_text(getattr(playlist, "uid", None)),
        kind=as_text(getattr(playlist, "kind", None)),
        playlist_uuid=getattr(playlist, "playlist_uuid", None),
        track_count=getattr(playlist, "track_count", None),
        raw=object_raw(playlist),
        tracks=[
            PlaylistTrackSchema(
                position=position,
                added_at=getattr(item, "timestamp", None),
                track_short_raw=object_raw(item),
                track=build_track_schema(item, track),
            )
            for position, (item, track) in enumerate(track_pairs, start=1)
        ],
    )
