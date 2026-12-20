from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import delete, distinct, func, select

from playlist_exporter.db.models import (
    ArtistModel,
    Base,
    PlaylistModel,
    PlaylistTrackModel,
    TrackArtistModel,
    TrackModel,
)
from playlist_exporter.db.session import create_database_engine, create_session_factory
from playlist_exporter.schemas import (
    DatabaseStatsSchema,
    ImportStatsSchema,
    TrackExportSchema,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from sqlalchemy.ext.asyncio import AsyncSession

    from playlist_exporter.schemas import (
        ArtistSchema,
        PlaylistSchema,
        PlaylistTrackSchema,
        TrackSchema,
    )


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class MusicRepository:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.engine = create_database_engine(database_url)
        self.session_factory = create_session_factory(self.engine)

    async def init_schema(self) -> None:
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def import_playlist(self, playlist: PlaylistSchema) -> ImportStatsSchema:
        await self.init_schema()

        now = utc_now()
        inserted_tracks = 0
        existing_tracks = 0

        async with self.session_factory() as session:
            await upsert_playlist(session, playlist, now)

            for playlist_track in playlist.tracks:
                if await session.get(TrackModel, playlist_track.track.track_key):
                    existing_tracks += 1
                else:
                    inserted_tracks += 1

                await upsert_track(session, playlist_track.track, now)
                await upsert_artists(
                    session,
                    playlist_track.track.track_key,
                    playlist_track.track.artists,
                    now,
                )
                await upsert_playlist_track(session, playlist.playlist_key, playlist_track, now)

            await session.commit()

        return ImportStatsSchema(
            playlist_title=playlist.title or "<без названия>",
            total_items=len(playlist.tracks),
            inserted_tracks=inserted_tracks,
            existing_tracks=existing_tracks,
            playlist_links=len(playlist.tracks),
        )

    async def read_tracks(self) -> list[TrackExportSchema]:
        await self.init_schema()

        async with self.session_factory() as session:
            playlist_tracks = (
                await session.scalars(
                    select(PlaylistTrackModel).order_by(
                        PlaylistTrackModel.position,
                        PlaylistTrackModel.track_key,
                    )
                )
            ).all()

            seen: set[str] = set()
            records: list[TrackExportSchema] = []
            for playlist_track in playlist_tracks:
                if playlist_track.track_key in seen:
                    continue

                seen.add(playlist_track.track_key)
                track = await session.get(TrackModel, playlist_track.track_key)
                if track is None:
                    continue

                artist_links = (
                    await session.scalars(
                        select(TrackArtistModel)
                        .where(TrackArtistModel.track_key == track.track_key)
                        .order_by(TrackArtistModel.position)
                    )
                ).all()
                artist_names: list[str] = []
                for link in artist_links:
                    artist = await session.get(ArtistModel, link.artist_id)
                    if artist is not None:
                        artist_names.append(artist.name)

                artists = ", ".join(artist_names)
                records.append(
                    TrackExportSchema(
                        track_key=track.track_key,
                        title=track.title,
                        artists=artists,
                        album=track.album_title,
                        duration_ms=track.duration_ms,
                        added_at=playlist_track.added_at,
                    )
                )

        return records

    async def read_database_stats(self) -> DatabaseStatsSchema:
        await self.init_schema()

        async with self.session_factory() as session:
            playlists = await count_rows(session, PlaylistModel.playlist_key)
            playlist_tracks = await count_rows(session, PlaylistTrackModel.track_key)
            tracks = await count_rows(session, TrackModel.track_key)
            artists = await count_rows(session, ArtistModel.artist_id)
            track_artists = await count_rows(session, TrackArtistModel.track_key)
            albums = await count_distinct(session, TrackModel.album_id)
        return DatabaseStatsSchema(
            playlists=playlists,
            playlist_tracks=playlist_tracks,
            tracks=tracks,
            artists=artists,
            track_artists=track_artists,
            albums=albums,
        )


async def upsert_playlist(session: AsyncSession, playlist: PlaylistSchema, now: str) -> None:
    model = await session.get(PlaylistModel, playlist.playlist_key)
    if model is None:
        model = PlaylistModel(playlist_key=playlist.playlist_key, first_seen_at=now)
        session.add(model)

    model.source_url = playlist.source_url
    model.title = playlist.title
    model.uid = playlist.uid
    model.kind = playlist.kind
    model.playlist_uuid = playlist.playlist_uuid
    model.track_count = playlist.track_count
    model.raw_json = playlist.raw
    model.updated_at = now


async def upsert_track(session: AsyncSession, track: TrackSchema, now: str) -> None:
    model = await session.get(TrackModel, track.track_key)
    if model is None:
        model = TrackModel(track_key=track.track_key, first_seen_at=now)
        session.add(model)

    model.track_id = track.track_id
    model.album_id = track.album_id
    model.album_title = track.album_title
    model.title = track.title
    model.version = track.version
    model.duration_ms = track.duration_ms
    model.available = track.available
    model.explicit = track.explicit
    model.raw_json = track.raw
    model.updated_at = now


async def read_artist_names(session: AsyncSession, track_key: str) -> Sequence[str]:
    artist_links = (
        await session.scalars(
            select(TrackArtistModel)
            .where(TrackArtistModel.track_key == track_key)
            .order_by(TrackArtistModel.position)
        )
    ).all()

    artist_names: list[str] = []
    for link in artist_links:
        artist = await session.get(ArtistModel, link.artist_id)
        if artist is not None:
            artist_names.append(artist.name)

    return artist_names


async def count_rows(session: AsyncSession, column: Any) -> int:
    return await session.scalar(select(func.count(column))) or 0


async def count_distinct(session: AsyncSession, column: Any) -> int:
    return (
        await session.scalar(select(func.count(distinct(column))).where(column.is_not(None))) or 0
    )


async def upsert_artists(
    session: AsyncSession,
    track_key: str,
    artists: list[ArtistSchema],
    now: str,
) -> None:
    await session.execute(delete(TrackArtistModel).where(TrackArtistModel.track_key == track_key))

    for position, artist in enumerate(artists, start=1):
        artist_model = await session.get(ArtistModel, artist.artist_id)
        if artist_model is None:
            artist_model = ArtistModel(artist_id=artist.artist_id, first_seen_at=now)
            session.add(artist_model)

        artist_model.name = artist.name
        artist_model.raw_json = artist.raw
        artist_model.updated_at = now
        session.add(
            TrackArtistModel(track_key=track_key, artist_id=artist.artist_id, position=position)
        )


async def upsert_playlist_track(
    session: AsyncSession,
    playlist_key: str,
    playlist_track: PlaylistTrackSchema,
    now: str,
) -> None:
    model = await session.get(
        PlaylistTrackModel,
        {"playlist_key": playlist_key, "track_key": playlist_track.track.track_key},
    )
    if model is None:
        model = PlaylistTrackModel(
            playlist_key=playlist_key,
            track_key=playlist_track.track.track_key,
            first_seen_at=now,
        )
        session.add(model)

    model.position = playlist_track.position
    model.added_at = playlist_track.added_at
    model.track_short_raw_json = playlist_track.track_short_raw
    model.updated_at = now
