"""Shared builders for ciboulai tests.

Payloads mirror the jsonTask documents posted to the api/ view by DAVAI.
"""

import json

from ciboulai.models import Ciboulexp, Note, Task, TaskInstance


def make_exp(xpid='dv-0001-test@user', user='user', reference=None, xpinfo=None, reference_path=''):
    return Ciboulexp.objects.create(
        xpid=xpid,
        user=user,
        reference=reference,
        reference_path=reference_path,
        xpinfo=json.dumps(xpinfo if xpinfo is not None else {'xpid': xpid, 'user': user}),
        json=json.dumps({}),
        summary='',
    )


def make_task(name='task1'):
    task, _ = Task.objects.get_or_create(name=name)
    return task


def payload(itself_symbol='OK', continuity=None, consistency=None):
    """Build a jsonTask document.

    itself_symbol='E' activates the continuity/consistency comparison logic
    in TaskInstance.updateSymbol; any other symbol short-circuits it.
    """
    doc = {'itself': {'Status': {'symbol': itself_symbol, 'text': 'status text', 'short': itself_symbol}}}
    if continuity is not None:
        doc['continuity'] = continuity
    if consistency is not None:
        doc['consistency'] = consistency
    return doc


def comparison(symbol):
    return {'comparisonStatus': {'symbol': symbol, 'text': f'comparison {symbol}', 'short': symbol}}


def make_ti(exp, task=None, doc=None, symbol='pd'):
    task = task or make_task()
    doc = doc if doc is not None else payload()
    return TaskInstance.objects.create(
        expRef=exp,
        taskRef=task,
        jsonTask=json.dumps(doc),
        symbol=symbol,
    )


def make_note(xpid='dv-0001-test@user', task='task1', message='a note'):
    return Note.objects.create(xpid=xpid, task=task, message=message)
