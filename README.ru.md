# Yandex Music Playlist Exporter

[English](README.md)

Сохраняет треки из плейлиста Яндекс Музыки в локальную БД и выгружает их в `txt` или `csv`.

## Требования

- Python `>=3.13`.
- `uv` для установки зависимостей и запуска команд.
- `just` опционально, только для коротких команд из `justfile`.

## Быстрый старт

```bash
uv sync
uv run python main.py init-env
uv run python main.py playlist
uv run python main.py export
uv run python main.py txt
uv run python main.py csv
```

`export` сохраняет метаданные в SQLite. `txt` и `csv` читают их из базы и
создают `tracks.txt` и `tracks.csv`. Для приватного плейлиста сначала выполните
`uv run python main.py auth`. Установка и сетевой импорт требуют интернета.
Выгрузка сохранённых данных и сборка M3U работают локально.

## Настройка

Команда `init-env` создаёт `.env` из `.env.example`:

```bash
just init-env
```

Без `just`:

```bash
uv run python main.py init-env
```

Содержимое `.env`:

```env
YANDEX_MUSIC_TOKEN=
PLAYLIST_URL=https://music.yandex.ru/playlists/lk.UUID
OUTPUT_FILE=tracks.txt
DATABASE_URL=sqlite+aiosqlite:///playlist.sqlite3
```

`PLAYLIST_URL` обязателен. Поддерживаются ссылки:

- `https://music.yandex.ru/playlists/lk.<uuid>`
- `https://music.yandex.ru/users/<user>/playlists/<id>`
- Такие же ссылки на домене `music.yandex.com`

`YANDEX_MUSIC_TOKEN` нужен для приватных плейлистов. Для публичного плейлиста его можно оставить пустым.

`DATABASE_URL` использует async-формат SQLAlchemy. По умолчанию это локальный SQLite-файл `playlist.sqlite3` через `aiosqlite`; старые `sqlite:///...` ссылки автоматически нормализуются в `sqlite+aiosqlite:///...`.

Применить миграции БД:

```bash
just migrate
```

Без `just`:

```bash
uv run alembic upgrade head
```

Если БД была создана старой версией приложения до Alembic, сначала сделай резервную копию `playlist.sqlite3`, затем пометь текущую схему как baseline и примени новые миграции:

```bash
uv run alembic stamp 20260804_0001
uv run alembic upgrade head
```

`.env`, стандартные выгрузки и локальные SQLite-файлы добавлены в `.gitignore`; не коммить токены и БД.

Сохранить ссылку на плейлист без ручного редактирования `.env`:

```bash
just playlist
```

Или передать ссылку сразу:

```bash
just set-playlist https://music.yandex.ru/playlists/lk.UUID
```

## Токен

Получить токен через OAuth Device Flow:

```bash
just auth
```

Команда покажет ссылку и код, дождётся подтверждения входа и сохранит `access_token` в `.env` как `YANDEX_MUSIC_TOKEN`.

Показать полный токен в терминале:

```bash
uv run python main.py auth --show
```

Проверить токен из `.env`:

```bash
just check-token
```

Передать токен явно:

```bash
uv run python main.py check-token --token y0_AgAAAA...
```

## Загрузка в БД

Запуск без подкоманды тоже загружает плейлист в БД:

```bash
just run
```

Явная команда загрузки:

```bash
just export
```

Переопределить ссылку и БД без изменения `.env`:

```bash
uv run python main.py export --playlist-url https://music.yandex.ru/users/USER/playlists/1234 --database-url sqlite+aiosqlite:///playlist.sqlite3
```

Пример для ссылки без пользователя:

```bash
uv run python main.py export --playlist-url https://music.yandex.ru/playlists/lk.UUID
```

Если Яндекс Музыка вернула `429`, подожди пару минут и повтори загрузку. Скрипт догружает недостающие треки пачками, чтобы не делать отдельный запрос на каждый трек.

## Выгрузка из БД

Посмотреть статистику по сохранённым данным:

```bash
just stats
```

В `txt` в формате `Исполнитель - Название`:

```bash
just txt
```

В `csv` с метаданными:

```bash
just csv
```

Явно выбрать формат и файл:

```bash
uv run python main.py dump --format csv --output-file tracks.csv
```

Показать текущую конфигурацию без раскрытия токена:

```bash
just config
```

## Перенос в Navidrome

Для одного плейлиста используйте отдельную пустую базу. Общий TXT/CSV-экспорт
объединяет треки из всех плейлистов в базе и сохраняет по одной строке на трек.
Если важны повторные вхождения, используйте входной CSV, в котором каждое
вхождение занимает собственную строку.

```bash
uv run python main.py export --database-url sqlite+aiosqlite:///my-playlist.sqlite3
uv run python main.py dump --format csv --database-url sqlite+aiosqlite:///my-playlist.sqlite3 --output-file my-playlist.csv
mkdir -p /srv/music/playlists
uv run python main.py navidrome my-playlist.csv \
  --music-dir /srv/music \
  --output /srv/music/playlists/my-playlist.m3u8 \
  --report my-playlist-report.json
```

Вместо CSV из SQLite можно передать UTF-8 CSV с колонками `Artist,Title`:

```csv
Artist,Title
Лунный берег,Маяк
Лунный берег,Прилив
Лунный берег,Маяк
```

Допустима и колонка `artists`, которую создаёт команда `csv`. M3U содержит
файлы в порядке строк входного CSV. Совпадение требует одинаковых тегов
исполнителя и названия после нормализации Unicode, регистра и пробелов.
Если файл содержит несколько значений тега исполнителя, они соединяются через
запятую и пробел. Имена файлов и каталогов, альбом и длительность на выбор не
влияют. Треки с несколькими кандидатами пропускаются.

JSON содержит число строк и совпадений, а для каждого пропуска — позицию
(с единицы), исполнителя и название. Статус `missing` означает отсутствие
совпадения, `ambiguous` сопровождается списком файлов относительно каталога
музыки. В `unreadable` перечислены файлы с нечитаемыми или неполными тегами
и файлы с неподходящими путями. Команда может завершиться успешно с пропусками.
Существующие M3U и JSON по указанным путям перезаписываются.

Храните M3U под корнем музыкальной библиотеки. Пути в M3U относительны
к самому файлу плейлиста, поэтому тот же каталог можно смонтировать внутрь
контейнера Navidrome, например как `/music`. На новом сервере создайте
первого администратора. Включите `AutoImportPlaylists` и запустите полное
сканирование библиотеки. Если задан `PlaylistsPath`, он должен включать
каталог плейлистов относительно корня библиотеки.
[Настройки Navidrome](https://www.navidrome.org/docs/usage/configuration/options/),
[правила путей M3U](https://github.com/navidrome/navidrome/discussions/2291).

Сценарий использует имеющиеся аудиофайлы и читает только их теги.

## Команды just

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

## Разработка

Основная структура:

- `main.py` - тонкий entrypoint.
- `playlist_exporter/cli.py` - Typer-команды.
- `playlist_exporter/use_cases/` - сценарии импорта, выгрузки, авторизации и настроек.
- `playlist_exporter/repositories/music_repository.py` - работа с БД.
- `playlist_exporter/db/models.py` - SQLAlchemy ORM модели.
- `migrations/` - Alembic-миграции БД.
- `playlist_exporter/schemas.py` и `settings.py` - Pydantic-схемы и настройки.
- Сетевые сценарии и SQLAlchemy repository полностью async.

Создать новую миграцию после изменения моделей:

```bash
just migration "describe change"
```

Линт:

```bash
uv run ruff check .
```

Форматирование:

```bash
uv run ruff format .
```

Проверка типов через `ty`:

```bash
uv run ty check .
```

Тесты:

```bash
uv run pytest
```

Фабрики Pydantic-схем для тестов находятся в `tests/factories.py` и используют `polyfactory`.

Быстрая офлайн-проверка без обращения к Яндекс Музыке:

```bash
just check
```

`just check` запускает линтер, проверку форматирования и типов, тесты, компиляцию Python и проверку импорта CLI.

## Лицензия

Проект распространяется по лицензии [MIT](LICENSE). Файлы конфигурации и
шаблоны миграций основаны на шаблонах Alembic. Уведомление об авторских
правах и текст лицензии Alembic включены в [licenses/Alembic.txt](licenses/Alembic.txt).
Сторонние библиотеки устанавливаются отдельно через `uv`.
