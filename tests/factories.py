from __future__ import annotations

from uuid import uuid4

from polyfactory.factories.pydantic_factory import ModelFactory

from playlist_exporter.schemas import (
    ArtistSchema,
    PlaylistSchema,
    PlaylistTrackSchema,
    TrackSchema,
)


class ArtistFactory(ModelFactory[ArtistSchema]):
    __model__ = ArtistSchema


class TrackFactory(ModelFactory[TrackSchema]):
    __model__ = TrackSchema


class PlaylistTrackFactory(ModelFactory[PlaylistTrackSchema]):
    __model__ = PlaylistTrackSchema


class PlaylistFactory(ModelFactory[PlaylistSchema]):
    __model__ = PlaylistSchema


def make_artist(artist_id: str | None = None, name: str | None = None) -> ArtistSchema:
    resolved_artist_id = artist_id or "100"
    resolved_name = name or "Artist"
    return ArtistFactory.build(
        artist_id=resolved_artist_id,
        name=resolved_name,
        raw={"id": resolved_artist_id, "name": resolved_name},
    )


def make_track(
    track_key: str | None = None,
    title: str | None = None,
    artists: list[ArtistSchema] | None = None,
) -> TrackSchema:
    resolved_track_key = track_key or "1:2"
    resolved_title = title or "Song"
    resolved_artists = artists or [make_artist()]
    track_id, album_id = resolved_track_key.split(":", maxsplit=1)

    return TrackFactory.build(
        track_key=resolved_track_key,
        track_id=track_id,
        album_id=album_id,
        album_title="Album",
        title=resolved_title,
        version=None,
        duration_ms=123_000,
        available=True,
        explicit=False,
        artists=resolved_artists,
        raw={
            "id": track_id,
            "title": resolved_title,
            "albums": [{"id": album_id, "title": "Album", "year": 2026, "genre": "rock"}],
        },
    )


def make_playlist_track(position: int = 1, track: TrackSchema | None = None) -> PlaylistTrackSchema:
    resolved_track = track or make_track()
    return PlaylistTrackFactory.build(
        position=position,
        added_at="2026-01-01T00:00:00+00:00",
        track_short_raw={"id": resolved_track.track_key, "position": position},
        track=resolved_track,
    )


def make_playlist(
    playlist_key: str | None = None,
    tracks: list[PlaylistTrackSchema] | None = None,
) -> PlaylistSchema:
    playlist_uuid = str(uuid4())
    resolved_tracks = tracks or [make_playlist_track(position=1)]
    return PlaylistFactory.build(
        playlist_key=playlist_key or f"uuid:{playlist_uuid}",
        source_url=f"https://music.yandex.ru/playlists/lk.{playlist_uuid}",
        title="Playlist",
        uid="1",
        kind="2",
        playlist_uuid=playlist_uuid,
        track_count=len(resolved_tracks),
        raw={"title": "playlist"},
        tracks=resolved_tracks,
    )
