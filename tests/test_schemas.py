from typing import Any

from playlist_exporter.schemas import build_playlist_schema, object_raw


class FakeApiObject:
    id: int | str | None
    name: str | None
    title: str | None
    albums: list["FakeApiObject"]
    artists: list["FakeApiObject"]
    version: str | None
    duration_ms: int | None
    available: bool | None
    explicit: bool | None
    track_id: str | None
    album_id: str | None
    timestamp: str | None
    playlist_uuid: str | None
    uid: int | None
    kind: int | None
    track_count: int | None

    def __init__(self, raw: dict[str, Any], **attrs: Any) -> None:
        self.raw = raw
        self.id = attrs.get("id")
        self.name = attrs.get("name")
        self.title = attrs.get("title")
        self.albums = attrs.get("albums", [])
        self.artists = attrs.get("artists", [])
        self.version = attrs.get("version")
        self.duration_ms = attrs.get("duration_ms")
        self.available = attrs.get("available")
        self.explicit = attrs.get("explicit")
        self.track_id = attrs.get("track_id")
        self.album_id = attrs.get("album_id")
        self.timestamp = attrs.get("timestamp")
        self.playlist_uuid = attrs.get("playlist_uuid")
        self.uid = attrs.get("uid")
        self.kind = attrs.get("kind")
        self.track_count = attrs.get("track_count")

    def to_dict(self) -> dict[str, Any]:
        return self.raw


def test_object_raw_normalizes_non_json_values() -> None:
    raw = object_raw(FakeApiObject({"id": 1, "value": object()}))

    assert raw["id"] == 1
    assert isinstance(raw["value"], str)


def test_build_playlist_schema_from_api_like_objects() -> None:
    artist = FakeApiObject({"id": 100, "name": "Artist"}, id=100, name="Artist")
    album = FakeApiObject({"id": 200, "title": "Album"}, id=200, title="Album")
    track = FakeApiObject(
        {"id": 300, "title": "Track"},
        id=300,
        title="Track",
        albums=[album],
        artists=[artist],
        version=None,
        duration_ms=123_000,
        available=True,
        explicit=False,
    )
    item = FakeApiObject(
        {"id": "300:200"},
        track_id="300:200",
        album_id="200",
        timestamp="2026-01-01T00:00:00+00:00",
    )
    playlist = FakeApiObject(
        {"title": "Playlist"},
        playlist_uuid="uuid",
        uid=1,
        kind=2,
        title="Playlist",
        track_count=1,
    )

    schema = build_playlist_schema(
        playlist,
        "https://music.yandex.ru/playlists/lk.uuid",
        [(item, track)],
    )

    assert schema.playlist_key == "uuid:uuid"
    assert schema.tracks[0].track.track_key == "300:200"
    assert schema.tracks[0].track.artists[0].name == "Artist"
