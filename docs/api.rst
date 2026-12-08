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
