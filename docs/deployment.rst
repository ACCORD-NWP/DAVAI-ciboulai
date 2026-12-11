Deployment
==========

Requirements: Python 3.9–3.12, the code in this repository, and a
database (start empty or :doc:`extract a subset <admin>` of an existing
one).

Docker
------

::

   docker compose up -d

The compose file requires ``DJANGO_SECRET_KEY`` (put it in a ``.env``
file next to ``docker-compose.yml`` or export it); optional variables:
``DJANGO_ALLOWED_HOSTS``, ``DAVAI_POST_PWD``::

   # .env
   DJANGO_SECRET_KEY=<random key>
   DJANGO_ALLOWED_HOSTS=ciboulai.example.fr
   DAVAI_POST_PWD=<ingest token>

The database is stored in the ``./data`` volume; on first start the
container migrates an empty database, collects the static files and
serves everything (application + static files) through gunicorn on
port 8000.

To start from an existing big database, copy it next to the compose file
and run the extraction once inside the container::

   cp /path/to/davaiprod.db.sqlite3 data/source.sqlite3
   docker compose run --rm web python manage.py extract_subset /data/source.sqlite3 --keep 1000

Manual (gunicorn + Apache/nginx)
--------------------------------

1. Install the dependencies::

      python3 -m venv /srv/ciboulai/venv
      /srv/ciboulai/venv/bin/pip install -r requirements.txt

2. Configure the environment (see :ref:`configuration`). Production needs
   at least::

      DJANGO_SECRET_KEY=<random key>
      DJANGO_DEBUG=
      DJANGO_ALLOWED_HOSTS=ciboulai.example.fr
      DJANGO_DB=/srv/ciboulai/data/davaiprod.db.sqlite3

3. Initialize and collect::

      cd DAVAI
      ../venv/bin/python manage.py migrate
      ../venv/bin/python manage.py collectstatic
      ../venv/bin/python manage.py createsuperuser   # optional, for /admin/

4. Run the application with gunicorn (here as a systemd unit; static
   files are served by whitenoise, so no reverse-proxy static rule is
   needed)::

      [Unit]
      Description=Ciboulaï
      After=network.target

      [Service]
      WorkingDirectory=/srv/ciboulai/DAVAI
      EnvironmentFile=/srv/ciboulai/env
      ExecStart=/srv/ciboulai/venv/bin/gunicorn DAVAI.wsgi:application --bind 127.0.0.1:8000 --workers 2
      Restart=always
      User=ciboulai

      [Install]
      WantedBy=multi-user.target

5. If you want the server on the network directly, use
   ``--bind 0.0.0.0:8000`` and put a reverse proxy (or a firewall)
   in front; the existing production setup with Apache serving
   ``/davaistatic/static/`` from ``DJANGO_STATIC_ROOT`` keeps working
   unchanged.

Reverse proxy under a sub-path
----------------------------

When the site is mounted under a sub-path (e.g. ``/davai/``), the
application URLs need the prefix stripped but the static URLs
(``/davaistatic/static/...``, from ``STATIC_URL``) must reach Django
unchanged. The sub-path must match ``DJANGO_URL_PREFIX`` (default
``/davai``), which the templates use to build every link. With nginx::

   # application: strip the /davai/ prefix
   location /davai/ {
       proxy_pass http://127.0.0.1:8000/;   # trailing "/" strips the prefix
   }

   # static files: forward the URI UNCHANGED (no path in proxy_pass)
   location /davaistatic/ {
       proxy_pass http://127.0.0.1:8000;    # no trailing path: URI as-is
   }

A common mistake is ``proxy_pass http://127.0.0.1:8000/static/;`` in the
static location: it rewrites ``/davaistatic/static/js/x.js`` into
``/static/static/js/x.js``, which Django does not serve — every static
file returns 404 and the browser falls back to cache. Static files can
also be served directly from disk, without touching Django::

   location /davaistatic/static/ {
       alias /srv/ciboulai/staticroot/static/;   # DJANGO_STATIC_ROOT
   }

Upgrading
---------

The database schema is managed by migrations; after pulling a new
version::

   pip install -r requirements.txt
   python manage.py migrate
   python manage.py collectstatic

then restart the service (gunicorn or ``docker compose up -d --build``).
