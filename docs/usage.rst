Usage
=====

The web interface is organized around *experiments* (identified by their
XPID, e.g. ``dv-0041-belenos@riette``) and the *tasks* they contain.

Main pages
----------

``/``
   Landing page: the most recent experiments (last 100), with one row per
   experiment and the symbol counters of its tasks.

   * ``?all=1`` lists every experiment instead of the recent ones.
   * ``?page=N`` paginates (10 experiments per page).
   * ``?old=1`` reads from the archive database (see :ref:`configuration`).

``/allTasks``
   One row per known task with its instance counters (total, ok, ko,
   crashed, nc) and the number of notes attached to it.

``/lastTaskInstances``
   The 100 most recently updated task instances.

``/lightView/<id>``
   Detailed view of one experiment: per-task table with status,
   continuity (comparison to the reference experiment), consistency,
   main metric and notes. Hidden xpinfo sections (``*_details``) are
   stripped from the environment summary.

``/taskView/<id>``
   All instances of one task across experiments, with their main metric
   and status.

``/notesview/``
   All notes, most recent first.

Symbols
-------

Each task instance carries a status symbol, displayed with the usual
DAVAI color code:

===== =================================================================
code meaning
===== =================================================================
ok    test passed (``OK``)
ko    test failed (``KO``, ``F``)
cr    crashed (``X``, ``X=R``, ``X:R?``)
tc    to be checked (``?``, ``+``, ``E!``)
se    scripting error (``!``, ``IF``)
nc    not conclusive (``0``, ``-``)
pd    pending: the task was ingested but has no status yet
===== =================================================================

For tasks whose own status is ``E`` ("expertise needed"), the symbol is
recomputed from the continuity and consistency comparison statuses of the
experiment (see :ref:`development` for the exact precedence).
