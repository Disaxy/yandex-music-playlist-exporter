import pytest

from playlist_exporter.playlist_url import parse_playlist_url


def test_parse_user_playlist_url() -> None:
    parsed = parse_playlist_url("https://music.yandex.ru/users/some-user/playlists/1234")

    assert parsed.user_id == "some-user"
    assert parsed.playlist_id == 1234
    assert parsed.playlist_uuid is None


def test_parse_uuid_playlist_url() -> None:
    parsed = parse_playlist_url(
        "https://music.yandex.ru/playlists/lk.3e96d86c-18c9-4698-b516-1816426b7a30"
    )

    assert parsed.user_id is None
    assert parsed.playlist_id is None
    assert parsed.playlist_uuid == "lk.3e96d86c-18c9-4698-b516-1816426b7a30"


def test_parse_playlist_url_rejects_unknown_url() -> None:
    with pytest.raises(ValueError, match="PLAYLIST_URL"):
        parse_playlist_url("https://example.com/nope")
