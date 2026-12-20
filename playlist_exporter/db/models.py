from __future__ import annotations

from typing import Any

from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class PlaylistModel(Base):
    __tablename__ = "playlists"

    playlist_key: Mapped[str] = mapped_column(primary_key=True)
    source_url: Mapped[str | None]
    title: Mapped[str | None]
    uid: Mapped[str | None]
    kind: Mapped[str | None]
    playlist_uuid: Mapped[str | None]
    track_count: Mapped[int | None]
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    first_seen_at: Mapped[str]
    updated_at: Mapped[str]

    tracks: Mapped[list[PlaylistTrackModel]] = relationship(back_populates="playlist")


class TrackModel(Base):
    __tablename__ = "tracks"

    track_key: Mapped[str] = mapped_column(primary_key=True)
    track_id: Mapped[str | None]
    album_id: Mapped[str | None]
    album_title: Mapped[str | None]
    title: Mapped[str]
    version: Mapped[str | None]
    duration_ms: Mapped[int | None]
    available: Mapped[bool | None]
    explicit: Mapped[bool | None]
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    first_seen_at: Mapped[str]
    updated_at: Mapped[str]

    artists: Mapped[list[TrackArtistModel]] = relationship(
        back_populates="track",
        order_by="TrackArtistModel.position",
    )


class ArtistModel(Base):
    __tablename__ = "artists"

    artist_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    first_seen_at: Mapped[str]
    updated_at: Mapped[str]


class TrackArtistModel(Base):
    __tablename__ = "track_artists"

    track_key: Mapped[str] = mapped_column(ForeignKey("tracks.track_key"), primary_key=True)
    artist_id: Mapped[str] = mapped_column(ForeignKey("artists.artist_id"), primary_key=True)
    position: Mapped[int]

    track: Mapped[TrackModel] = relationship(back_populates="artists")
    artist: Mapped[ArtistModel] = relationship()


class PlaylistTrackModel(Base):
    __tablename__ = "playlist_tracks"

    playlist_key: Mapped[str] = mapped_column(
        ForeignKey("playlists.playlist_key"),
        primary_key=True,
    )
    track_key: Mapped[str] = mapped_column(ForeignKey("tracks.track_key"), primary_key=True)
    position: Mapped[int]
    added_at: Mapped[str | None]
    track_short_raw_json: Mapped[dict[str, Any]] = mapped_column(JSON)
    first_seen_at: Mapped[str]
    updated_at: Mapped[str]

    playlist: Mapped[PlaylistModel] = relationship(back_populates="tracks")
    track: Mapped[TrackModel] = relationship()
