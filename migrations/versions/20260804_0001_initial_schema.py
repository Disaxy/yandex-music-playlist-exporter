"""initial schema

Revision ID: 20260804_0001
Revises:
Create Date: 2026-08-04 00:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260804_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "artists",
        sa.Column("artist_id", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("raw_json", sa.JSON(), nullable=False),
        sa.Column("first_seen_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("artist_id"),
    )
    op.create_table(
        "playlists",
        sa.Column("playlist_key", sa.String(), nullable=False),
        sa.Column("source_url", sa.String(), nullable=True),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("uid", sa.String(), nullable=True),
        sa.Column("kind", sa.String(), nullable=True),
        sa.Column("playlist_uuid", sa.String(), nullable=True),
        sa.Column("track_count", sa.Integer(), nullable=True),
        sa.Column("raw_json", sa.JSON(), nullable=False),
        sa.Column("first_seen_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("playlist_key"),
    )
    op.create_table(
        "tracks",
        sa.Column("track_key", sa.String(), nullable=False),
        sa.Column("track_id", sa.String(), nullable=True),
        sa.Column("album_id", sa.String(), nullable=True),
        sa.Column("album_title", sa.String(), nullable=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("version", sa.String(), nullable=True),
        sa.Column("duration_ms", sa.Integer(), nullable=True),
        sa.Column("available", sa.Boolean(), nullable=True),
        sa.Column("explicit", sa.Boolean(), nullable=True),
        sa.Column("raw_json", sa.JSON(), nullable=False),
        sa.Column("first_seen_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("track_key"),
    )
    op.create_table(
        "playlist_tracks",
        sa.Column("playlist_key", sa.String(), nullable=False),
        sa.Column("track_key", sa.String(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("added_at", sa.String(), nullable=True),
        sa.Column("track_short_raw_json", sa.JSON(), nullable=False),
        sa.Column("first_seen_at", sa.String(), nullable=False),
        sa.Column("updated_at", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["playlist_key"], ["playlists.playlist_key"]),
        sa.ForeignKeyConstraint(["track_key"], ["tracks.track_key"]),
        sa.PrimaryKeyConstraint("playlist_key", "track_key"),
    )
    op.create_table(
        "track_artists",
        sa.Column("track_key", sa.String(), nullable=False),
        sa.Column("artist_id", sa.String(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["artist_id"], ["artists.artist_id"]),
        sa.ForeignKeyConstraint(["track_key"], ["tracks.track_key"]),
        sa.PrimaryKeyConstraint("track_key", "artist_id"),
    )


def downgrade() -> None:
    op.drop_table("track_artists")
    op.drop_table("playlist_tracks")
    op.drop_table("tracks")
    op.drop_table("playlists")
    op.drop_table("artists")
