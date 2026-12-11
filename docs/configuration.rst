.. _configuration:

Configuration
=============

All deployment-specific values are environment variables. Defaults match
a development setup run from the ``DAVAI`` directory.

================================ ========================================================== =======================================================================
variable                         default                                                    meaning
================================ ========================================================== =======================================================================
``DJANGO_SECRET_KEY``            ``django-insuieueeuieauie...``                             Django secret key. **Set a random value in production.**
``DJANGO_DEBUG``                 off                                                        ``1`` or ``true`` enables debug mode and static file serving.
``DJANGO_ALLOWED_HOSTS``         ``www-davai.umr-cnrm.fr,...``                              Comma-separated list of hosts the site answers to.
``DJANGO_DB``                    ``davaiprod.db.sqlite3``                                   SQLite file of the main database (relative paths are resolved against the project directory).
``DJANGO_OLD_DB``                same as ``DJANGO_DB``                                      SQLite file of the archive database used by ``/?old=1``.
``DJANGO_STATIC_ROOT``           ``staticroot/``                                            Target directory of ``collectstatic``.
``DJANGO_URL_PREFIX``            ``/davai``                                                 Public sub-path the site is mounted under; template links are built from it. Empty means a root mount.
``DAVAI_POST_PWD``               unset                                                      Ingest token: ``/api/`` refuses POSTs whose ``token`` field differs.
================================ ========================================================== =======================================================================

Generating a secret key::

   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
