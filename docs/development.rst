.. _development:

Development
===========

Quick start
-----------

::

   git clone <repository> && cd <repository>
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
   cd DAVAI
   DJANGO_DEBUG=1 ../.venv/bin/python manage.py migrate
   DJANGO_DEBUG=1 ../.venv/bin/python manage.py runserver

The site answers on http://127.0.0.1:8000/ (debug mode serves the static
files; add ``DJANGO_ALLOWED_HOSTS`` when binding another interface).

Tests
-----

The test suite (pytest + pytest-django) runs against a throwaway in-memory
database::

   .venv/bin/python -m pytest

It covers the models (``TaskInstance.updateSymbol`` logic, summaries,
symbol colors), all pages, the JSON endpoints and the ``/api/`` ingest
protocol. Test data builders live in
``DAVAI/ciboulai/tests/factories.py``.

Lint and format
---------------

Ruff checks and formats the codebase; both must pass in CI::

   .venv/bin/ruff check DAVAI
   .venv/bin/ruff format --check DAVAI

Continuous integration
----------------------

The GitHub Actions workflow (``.github/workflows/ci.yml``) runs on every
push and pull request:

* ``lint`` job: ruff check + format check;
* ``test`` job: pytest on Python 3.9, 3.11 and 3.12.

Documentation
-------------

This documentation is built with Sphinx and published to GitHub Pages on
every push to ``master`` (``.github/workflows/docs.yml``)::

   .venv/bin/pip install -r requirements-docs.txt
   .venv/bin/sphinx-build -b html docs docs/_build/html

Symbol recomputation logic
--------------------------

``TaskInstance.updateSymbol`` derives the stored symbol from the task
document, in this order:

1. if the task's own status is not ``E``: map it directly
   (``OK`` -> ok, ``KO``/``F`` -> ko, ``X`` variants -> cr, ``?``/``+``/``E!`` -> tc,
   ``!``/``IF`` -> se, ``0``/``-`` -> nc);
2. if it is ``E`` and continuity or consistency is missing: ``tc``;
3. if continuity has no comparison status: ``tc``;
4. otherwise look at the continuity and consistency comparison symbols:
   ``KO`` wins over ``?`` (tc), ``!`` (se), ``OK`` (ok); anything else
   gives ``nc``;
5. any error (unknown status, missing keys) leaves the symbol ``pd``
   (pending).
