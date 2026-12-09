Management commands
===================

``extract_subset``
------------------

Rebuilds a **fresh** database containing only the ``N`` most recent
experiments of an existing one. This is the recommended way to start a
new installation or to shrink a database that grew too big::

   python manage.py extract_subset <source.sqlite3> --keep 1000 --target davaiprod.db.sqlite3

* the target database is created from scratch with the full migration
  history, then filled with the latest experiments, their task
  instances, notes and gmap references;
  ``reference_id`` is preserved only when the referenced experiment
  belongs to the subset;
* the target is never overwritten unless ``--force`` is given;
* the source database is only read.

A 7.9 GB production database shrinks to about 2.3 GB with ``--keep
1000``; the command runs in about a minute.

Standard commands
-----------------

``python manage.py migrate``
   Creates/updates the database schema. With ``DJANGO_DB`` pointing to a
   non-existent file, this bootstraps an empty database.

``python manage.py createsuperuser``
   Creates an admin user for ``/admin/`` (see `Django admin account`_
   for the docker recipe and non-interactive variant).

``python manage.py collectstatic``
   Gathers static files into ``DJANGO_STATIC_ROOT`` for the web server.

.. _Django admin account:

Django admin account
--------------------

Under docker, every ``manage.py`` command runs through
``docker compose exec web`` (from the directory holding
``docker-compose.yml``). The first admin account is created with::

   docker compose exec web python manage.py createsuperuser

The non-interactive variant is handy from a script or a provisioning
tool::

   docker compose exec -e DJANGO_SUPERUSER_PASSWORD='s3cret' web \
       python manage.py createsuperuser --noinput --username mary --email mary@example.fr

The account is immediately usable on ``/admin/`` and with the
:doc:`ciboulai-admin CLI <api>` (a superuser passes the delete
permission check).

Day-to-day operations (docker)
------------------------------

The kind of things an admin wants to do on a running instance. When the
container is down, replace ``exec`` with ``docker compose run --rm``.

Reset a user's password::

   docker compose exec web python manage.py changepassword mary

Promote an existing user to staff: staff users can log into ``/admin/``
and use ``ciboulai-admin --filter``; deletion additionally requires the
Django delete permission, which superusers have::

   docker compose exec web python manage.py shell -c \
      "from django.contrib.auth import get_user_model; get_user_model().objects.filter(username='mary').update(is_staff=True)"

Delete experiments (or task instances, or notes) hosted on a machine you
cannot log into, from anywhere the site is reachable -- filter first,
review the pks, then delete (the CLI asks for a confirmation)::

   ciboulai-admin --url https://host/davai --filter -o ciboulexp -q '{"user": "mary"}'
   -> [3305, 3310, 3452]
   ciboulai-admin --url https://host/davai --delete -o ciboulexp -l "[3305,3310]"

Shrink the database to the most recent experiments (see
``extract_subset`` above). Stop the container first: the extraction
reads the live file and should not run against a moving database::

   docker compose stop web
   docker compose run --rm web python manage.py extract_subset \
       /data/davaiprod.db.sqlite3 --keep 1000 --target /data/new.sqlite3
   mv data/davaiprod.db.sqlite3 data/old.sqlite3 && mv data/new.sqlite3 data/davaiprod.db.sqlite3
   docker compose up -d web

Backup the database: it is a single sqlite file, copying it is enough::

   docker compose cp web:/data/davaiprod.db.sqlite3 backup-$(date +%F).sqlite3

Follow the application logs (requests, gunicorn)::

   docker compose logs -f web
