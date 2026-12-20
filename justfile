set dotenv-load

default:
    just --list

sync:
    uv sync

run:
    uv run python main.py

export:
    uv run python main.py export

dump:
    uv run python main.py dump

txt:
    uv run python main.py txt

csv:
    uv run python main.py csv

playlist:
    uv run python main.py playlist

set-playlist url:
    uv run python main.py playlist "{{url}}"

auth:
    uv run python main.py auth

check-token:
    uv run python main.py check-token

init-env:
    uv run python main.py init-env

config:
    uv run python main.py config

stats:
    uv run python main.py stats

migrate:
    uv run alembic upgrade head

migration message:
    uv run alembic revision --autogenerate -m "{{message}}"

migration-status:
    uv run alembic current

lint:
    uv run ruff check .

lint-fix:
    uv run ruff check --fix .

format:
    uv run ruff format .

format-check:
    uv run ruff format --check .

typecheck:
    uv run ty check .

test:
    uv run pytest

compile:
    uv run python -m compileall -q main.py playlist_exporter

smoke:
    uv run python -c "import playlist_exporter.cli"

check: lint format-check typecheck test compile smoke
