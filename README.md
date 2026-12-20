# Yandex Music Playlist Exporter

[Русский](README.ru.md)

Save track metadata from Yandex Music playlists to a local SQLite database and export it as TXT or CSV. You can also match tracks to audio files you already have and build an M3U playlist for Navidrome.

## Requirements

- Python 3.13 or newer
- `uv` to install dependencies and run commands
- Optional `just` for shortcuts from the `justfile`

## Quick start

```bash
uv sync
uv run python main.py init-env
uv run python main.py playlist
uv run python main.py export
uv run python main.py txt
uv run python main.py csv
```

For a private playlist, run `uv run python main.py auth` before importing. Installing dependencies and importing from Yandex Music require internet access. TXT and CSV exports and M3U generation run locally. The default export files are `tracks.txt` and `tracks.csv`.

## Configuration

Run `just init-env` or `uv run python main.py init-env` to create `.env` from `.env.example`:

```env
YANDEX_MUSIC_TOKEN=
PLAYLIST_URL=https://music.yandex.ru/playlists/lk.UUID
OUTPUT_FILE=tracks.txt
DATABASE_URL=sqlite+aiosqlite:///playlist.sqlite3
```

Set `PLAYLIST_URL` to a playlist link such as `https://music.yandex.ru/playlists/lk.<uuid>` or `https://music.yandex.ru/users/<user>/playlists/<id>`. The same formats work on `music.yandex.com`. Leave `YANDEX_MUSIC_TOKEN` empty for public playlists.

Run `just playlist` to enter the URL interactively, or pass it directly:

```bash
just set-playlist https://music.yandex.ru/playlists/lk.UUID
```

The default database is `playlist.sqlite3`. The app uses SQLAlchemy's async URL format and automatically converts `sqlite:///...` URLs to `sqlite+aiosqlite:///...`.

To apply migrations, run `just migrate` or `uv run alembic upgrade head`. If a version of the app predating Alembic created your database, back up `playlist.sqlite3` before marking the existing schema as the baseline:

```bash
uv run alembic stamp 20260804_0001
uv run alembic upgrade head
```

Git ignores `.env`, the default exports, and local SQLite files. Keep tokens and database files out of commits.

## Authentication

`just auth` starts the OAuth Device Flow. Open the displayed link, enter the code, and approve the sign-in. The command saves the access token to `.env` as `YANDEX_MUSIC_TOKEN`.

```bash
# Show the full token in the terminal
uv run python main.py auth --show

# Check the configured token
just check-token

# Check a token supplied on the command line
uv run python main.py check-token --token y0_AgAAAA...
```

Use `just config` to view your settings with the token masked.

## Import and export

`just run` runs the CLI without a subcommand and imports the configured playlist. `just export` does the same explicitly. You can override settings for a single run:

```bash
uv run python main.py export --playlist-url https://music.yandex.ru/users/USER/playlists/1234 --database-url sqlite+aiosqlite:///playlist.sqlite3
uv run python main.py export --playlist-url https://music.yandex.ru/playlists/lk.UUID
```

The importer fetches missing track details in batches. If Yandex Music returns HTTP `429`, wait a few minutes and retry.

```bash
just stats
just txt
just csv
uv run python main.py dump --format csv --output-file tracks.csv
```

`stats` summarizes the saved data. TXT uses one `Artist - Title` line per track. CSV includes track metadata.

## Import a playlist into Navidrome

Use a separate empty database to export a single playlist. TXT and CSV exports combine tracks from every playlist in the selected database and write one row per track. To preserve repeated entries, use an input CSV with one row for each occurrence.

```bash
uv run python main.py export --database-url sqlite+aiosqlite:///my-playlist.sqlite3
uv run python main.py dump --format csv --database-url sqlite+aiosqlite:///my-playlist.sqlite3 --output-file my-playlist.csv
mkdir -p /srv/music/playlists
uv run python main.py navidrome my-playlist.csv \
  --music-dir /srv/music \
  --output /srv/music/playlists/my-playlist.m3u8 \
  --report my-playlist-report.json
```

You can also supply a UTF-8 CSV with `Artist,Title` columns. The command accepts the `artists` column produced by the CSV export.

```csv
Artist,Title
Лунный берег,Маяк
Лунный берег,Прилив
Лунный берег,Маяк
```

The M3U follows CSV row order. Matching compares audio tags for artist and title after normalizing Unicode, case, and whitespace. Multiple artist tag values are joined with a comma and a space. Matching uses only those tags. Rows with multiple candidates are skipped.

The JSON report lists row and match counts. For each skipped row, it includes the one-based position, artist, and title. `missing` means there was no match. `ambiguous` includes candidate paths relative to the music directory. `unreadable` lists files with unreadable or incomplete tags or unsupported paths. The command can succeed with skipped rows and overwrites existing files at the specified M3U and JSON paths. It only reads tags from existing audio files.

Keep the M3U under the music library root. Its paths are relative to the playlist file, so you can mount the same library inside a Navidrome container at a path such as `/music`. On a new server, create the first administrator. Enable `AutoImportPlaylists` and run a full library scan. If you set `PlaylistsPath`, include the playlist directory relative to the library root. [Navidrome configuration](https://www.navidrome.org/docs/usage/configuration/options/), [M3U path rules](https://github.com/navidrome/navidrome/discussions/2291).

## just shortcuts

```bash
just --list
just sync
just init-env
just run
just export
just txt
just csv
just dump
just playlist
just set-playlist https://music.yandex.ru/playlists/lk.UUID
just auth
just check-token
just config
just stats
just migrate
just migration "add new table"
just migration-status
just lint
just lint-fix
just format
just format-check
just typecheck
just test
just compile
just smoke
just check
```

## Development

```bash
just --list
just migration "describe change"
just migration-status
uv run ruff check .
uv run ruff format .
uv run ty check .
uv run pytest
just check
```

`just check` runs linting, the format check, type checking, tests, bytecode compilation, and a CLI import check. It runs offline.

- `main.py` starts the Typer CLI defined in `playlist_exporter/cli.py`.
- `playlist_exporter/use_cases/` contains the application workflows.
- `playlist_exporter/repositories/music_repository.py` handles persistence with async SQLAlchemy. ORM models live in `playlist_exporter/db/models.py`.
- `migrations/` contains Alembic database migrations.
- `playlist_exporter/schemas.py` and `playlist_exporter/settings.py` define the Pydantic models. Test factories in `tests/factories.py` use `polyfactory`.
- Network requests use an asynchronous Yandex Music client.

## License

The project uses the [MIT license](LICENSE). Migration configuration and templates are based on Alembic templates. The Alembic copyright notice and license are in [licenses/Alembic.txt](licenses/Alembic.txt). Third-party libraries are installed separately through `uv`.
