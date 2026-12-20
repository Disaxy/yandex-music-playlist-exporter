import pytest

from playlist_exporter.repositories.music_repository import MusicRepository
from playlist_exporter.schemas import ArtistSchema, PlaylistSchema, PlaylistTrackSchema, TrackSchema
from tests.factories import make_artist, make_playlist, make_playlist_track, make_track


@pytest.fixture
def database_url(tmp_path) -> str:
    return f"sqlite+aiosqlite:///{tmp_path / 'tracks.sqlite3'}"


@pytest.fixture
def repository(database_url: str) -> MusicRepository:
    return MusicRepository(database_url)


@pytest.fixture
def artist() -> ArtistSchema:
    return make_artist(name="Artist")


@pytest.fixture
def track(artist: ArtistSchema) -> TrackSchema:
    return make_track(track_key="1:2", title="Song", artists=[artist])


@pytest.fixture
def playlist_track(track: TrackSchema) -> PlaylistTrackSchema:
    return make_playlist_track(position=1, track=track)


@pytest.fixture
def playlist(playlist_track: PlaylistTrackSchema) -> PlaylistSchema:
    return make_playlist(tracks=[playlist_track])
