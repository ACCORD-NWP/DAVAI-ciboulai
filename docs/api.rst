HTTP API
========

Data ingestion
--------------

``POST /api/`` (CSRF-exempt, token-protected)

Feeds the database from the DAVAI harness. All requests are form-encoded
``POST`` with a ``token`` field matching the ``DAVAI_POST_PWD`` environment
variable. The response is a JSON document with ``returnCode`` (0 on
success) and a human-readable ``message``.

``type=xpinfo``
   Registers or resets an experiment. ``jsonData`` must be a JSON document
   containing an ``xpinfo`` key::

      {"xpinfo": {"xpid": "dv-0001@user", "user": "user", "ref_xpid": "dv-0000@user"}}

   ``ref_xpid`` links the experiment to its reference. When the reference
   is not a registered experiment, an optional ``ref_xpid_path`` is kept
   in the ``reference_path`` field and displayed as plain text instead.

   Re-posting an existing XPID resets the experiment (its task instances
   are deleted, xpinfo is replaced).

``type=task``, ``taskinfo`` or ``statictaskinfo``
   Adds or updates the tasks of an experiment. ``jsonData`` is a JSON
   document mapping task names to their task document::

      {"mytask": {"itself": {"Status": {"symbol": "OK"}}}}

   The experiment must already exist (post ``type=xpinfo`` first). A
   partial task document (without ``itself``) is merged into the stored
   one. The task symbol is recomputed on ingest.

Read endpoints
--------------

``GET /getSummary/<xpid or id>``
   JSON summary of an experiment: id, user, xpid, reference xpid (``null``
   if none) and per-symbol counts.

``GET /updateSymbols/<xpid or id>``
   Recomputes the status symbol of every task instance of an experiment.

``GET /addNote/?xpid=...&task=...&message=...``
   Attaches a note to a task of an experiment.

``GET /ajaxXpids/``
   JSON list of ``[{"xpid": ..., "pk": ...}]`` sorted by xpid descending.

``GET /ajaxLoadModal/?ciboulexpId=...&modalId=...``
   HTML fragments of a task instance detail, for the light-view modal.
   Unknown identifiers return a JSON error message instead of an exception.


Admin endpoints
---------------

These endpoints back the ``ciboulai-admin`` CLI (``tools/ciboulai-admin``,
a standalone script: standard library only, copy it anywhere). They
authenticate a Django staff account posted as ``user``/``password`` form
fields, and only accept a whitelisted ``object``: ``ciboulexp``,
``taskinstance`` or ``note``. Deleting additionally requires the Django
delete permission on the object (superusers have it) and an explicit
``confirm=yes``.

``POST /api/admin/filter/``
   Fields: ``user``, ``password``, ``object``, ``query`` (a JSON object of
   ORM lookups, e.g. ``{"user": "someone", "xpid__startswith": "dv-0034"}``;
   the default ``{}`` matches every row) and ``void=1`` to keep only
   objects with no row in their main relation (``ciboulexp``: experiments
   without any task instance; combines with ``query``). Returns
   ``{"message": "OK", "object": ..., "count": ..., "pks": [...]}``.

``POST /api/admin/delete/``
   Fields: ``user``, ``password``, ``object``, ``ids`` (a JSON list of
   pks), ``confirm=yes``. Deletes the rows and cascades through foreign
   keys (deleting a ``ciboulexp`` deletes its task instances); returns
   ``{"message": "OK", "object": ..., "deleted": <total>, "detail":
   {<app.model>: <count>, ...}}``. Notes attached by xpid to a deleted
   experiment are not cascade-deleted.

CLI usage::

   ciboulai-admin --url https://host/davai --filter -o ciboulexp -q '{"user": "someone"}'
   -> [101, 103, 105]
   ciboulai-admin --url https://host/davai --delete -o ciboulexp -l "[101,103,105]"

Useful queries for ``-q`` -- any ORM lookup on the object's fields works
(``updated`` is a UTC datetime field)::

   {"user": "mary"}                                  experiments of user mary
   {"xpid__startswith": "dv-0034"}                   experiments with an xpid prefix
   {"updated__lt": "2026-06-01T00:00:00Z"}           not updated since 2026-06-01
   {"updated__gt": "2026-06-01T00:00:00Z"}          updated after 2026-06-01
   {"updated__range": ["2026-01-01T00:00:00Z",
                       "2026-06-01T00:00:00Z"]}      updated between two dates

Purge old experiments: filter on ``updated__lt``, review the pks, then
delete (timestamps are UTC)::

   ciboulai-admin --filter -o ciboulexp -q '{"updated__lt": "2026-06-01T00:00:00Z"}'
   -> [3305, 3310, 3452]
   ciboulai-admin --delete -o ciboulexp -l "[3305,3310,3452]"

Purge empty experiments -- those without any task instance (combines
with ``-q`` to further narrow)::

   ciboulai-admin --filter -o ciboulexp --void
   -> [3305, 3310, 3452]
   ciboulai-admin --filter -o ciboulexp --void -q '{"updated__lt": "2026-06-01T00:00:00Z"}'
   ciboulai-admin --delete -o ciboulexp -l "[3305,3310,3452]"

The url also comes from the ``CIBOULAI_URL`` environment variable; Django
credentials are prompted (or set ``CIBOULAI_DJANGO_USER`` /
``CIBOULAI_DJANGO_PASSWORD``). When the site sits behind a nginx
htpasswd, pass the gateway credentials with ``--http-user`` /
``--http-pass`` (or ``CIBOULAI_HTTP_USER`` / ``CIBOULAI_HTTP_PASSWORD``).
