# Ciboulaï

Ciboulaï is the visualisation web interface for **DAVAI**, the testing
harness of the Météo-France NWP models.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r requirements-dev.txt
cd DAVAI
DJANGO_DEBUG=1 ../.venv/bin/python manage.py migrate
DJANGO_DEBUG=1 ../.venv/bin/python manage.py runserver
```

The site answers on http://127.0.0.1:8000/.

With Docker:

```bash
echo "DJANGO_SECRET_KEY=$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')" > .env
docker compose up -d
```

## Documentation

The full documentation (usage, HTTP API, configuration, management
commands, deployment) is in [docs/](docs/) and published on GitHub Pages.

## Development

```bash
.venv/bin/python -m pytest          # test suite
.venv/bin/ruff check DAVAI          # lint
.venv/bin/ruff format --check DAVAI # format check
```

CI (GitHub Actions) runs lint and tests on every push and pull request.
