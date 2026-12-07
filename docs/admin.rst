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
   Creates an admin user for ``/admin/``.

``python manage.py collectstatic``
   Gathers static files into ``DJANGO_STATIC_ROOT`` for the web server.
