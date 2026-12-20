import pytest

from playlist_exporter.repositories.music_repository import MusicRepository
from playlist_exporter.schemas import PlaylistSchema


@pytest.mark.asyncio
async def test_import_playlist_inserts_and_deduplicates_tracks(
    repository: MusicRepository,
    playlist: PlaylistSchema,
) -> None:
    first_stats = await repository.import_playlist(playlist)
    second_stats = await repository.import_playlist(playlist)
    tracks = await repository.read_tracks()

    assert first_stats.inserted_tracks == 1
    assert first_stats.existing_tracks == 0
    assert second_stats.inserted_tracks == 0
    assert second_stats.existing_tracks == 1
    assert len(tracks) == 1
    assert tracks[0].title == "Song"
    assert tracks[0].artists == "Artist"


@pytest.mark.asyncio
async def test_repository_normalizes_plain_sqlite_url(tmp_path) -> None:
    database_url = f"sqlite:///{tmp_path / 'tracks.sqlite3'}"
    repository = MusicRepository(database_url)

    assert await repository.read_tracks() == []


@pytest.mark.asyncio
async def test_repository_reads_database_stats(
    repository: MusicRepository,
    playlist: PlaylistSchema,
) -> None:
    await repository.import_playlist(playlist)
    stats = await repository.read_database_stats()

    assert stats.playlists == 1
    assert stats.playlist_tracks == 1
    assert stats.tracks == 1
    assert stats.artists == 1
    assert stats.track_artists == 1
    assert stats.albums == 1
