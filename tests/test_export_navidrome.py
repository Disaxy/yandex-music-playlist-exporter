import json
from pathlib import Path

from mutagen.id3 import ID3, TIT2, TPE1
from typer.testing import CliRunner

from playlist_exporter.cli import app


def write_mp3(path: Path, artist: str, title: str) -> None:
    frame = bytes.fromhex("fffb9064") + bytes(413)
    path.write_bytes(frame * 6)
    tags = ID3()
    tags.add(TPE1(encoding=3, text=[artist]))
    tags.add(TIT2(encoding=3, text=[title]))
    tags.save(path)


def test_navidrome_command_uses_tags_and_csv_order(tmp_path: Path) -> None:
    music = tmp_path / "music"
    music.mkdir()
    playlists = music / "playlists"
    playlists.mkdir()
    write_mp3(music / "01.mp3", "Артист", "Второй")
    write_mp3(music / "02.mp3", "Артист", "Первый")
    write_mp3(music / "03.mp3", "Артист", "Дубль")
    write_mp3(music / "04.mp3", "Артист", "Дубль")
    (music / "broken.mp3").touch()
    tracks = tmp_path / "tracks.csv"
    tracks.write_text(
        "track_key,artists,title\na,артист, Первый \nb,Артист,Нет\nc,Артист,Дубль\n"
        "d,Артист,Второй\na,Артист,Первый\n",
        encoding="utf-8",
    )
    output = playlists / "mix.m3u8"
    report = tmp_path / "report.json"

    result = CliRunner().invoke(
        app,
        [
            "navidrome",
            str(tracks),
            "--music-dir",
            str(music),
            "--output",
            str(output),
            "--report",
            str(report),
        ],
    )

    assert result.exit_code == 0, result.output
    assert output.read_text(encoding="utf-8") == "#EXTM3U\n../02.mp3\n../01.mp3\n../02.mp3\n"
    data = json.loads(report.read_bytes())
    assert (data["total"], data["matched"]) == (5, 3)
    assert [(item["position"], item["status"]) for item in data["issues"]] == [
        (2, "missing"),
        (3, "ambiguous"),
    ]
    assert data["issues"][1]["candidates"] == ["03.mp3", "04.mp3"]
    assert data["unreadable"] == ["broken.mp3"]


def test_navidrome_command_rejects_missing_columns(tmp_path: Path) -> None:
    tracks = tmp_path / "tracks.csv"
    tracks.write_text("title\nПервый\n", encoding="utf-8")
    output = tmp_path / "mix.m3u8"
    report = tmp_path / "report.json"

    result = CliRunner().invoke(
        app,
        [
            "navidrome",
            str(tracks),
            "--music-dir",
            str(tmp_path),
            "--output",
            str(output),
            "--report",
            str(report),
        ],
    )

    assert result.exit_code == 2
    assert not output.exists()
    assert not report.exists()
