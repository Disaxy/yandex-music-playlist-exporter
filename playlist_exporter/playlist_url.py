import re
from dataclasses import dataclass

USER_PLAYLIST_URL_RE = re.compile(
    r"music\.yandex\.(?:ru|com)/users/(?P<user_id>[^/]+)/playlists/(?P<playlist_id>\d+)"
)
PLAYLIST_UUID_URL_RE = re.compile(r"music\.yandex\.(?:ru|com)/playlists/(?P<playlist_uuid>[^/?#]+)")


@dataclass(frozen=True)
class PlaylistUrl:
    user_id: str | None = None
    playlist_id: int | None = None
    playlist_uuid: str | None = None


def parse_playlist_url(url: str) -> PlaylistUrl:
    user_playlist_match = USER_PLAYLIST_URL_RE.search(url)
    if user_playlist_match is not None:
        return PlaylistUrl(
            user_id=user_playlist_match.group("user_id"),
            playlist_id=int(user_playlist_match.group("playlist_id")),
        )

    playlist_uuid_match = PLAYLIST_UUID_URL_RE.search(url)
    if playlist_uuid_match is not None:
        return PlaylistUrl(playlist_uuid=playlist_uuid_match.group("playlist_uuid"))

    msg = (
        "PLAYLIST_URL должен быть ссылкой вида "
        "https://music.yandex.ru/users/<user>/playlists/<id> или "
        "https://music.yandex.ru/playlists/<uuid>"
    )
    raise ValueError(msg)
