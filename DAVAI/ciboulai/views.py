import json
import os
from collections import Counter
from math import ceil

from django.contrib.auth import authenticate
from django.db import transaction
from django.db.models import Count, Max, Q
from django.http import Http404, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from template_tags.custom_tags import prettyJson3

from .models import Ciboulexp, GmapReference, Note, Task, TaskInstance
from .tasks import updateCiboulexp


def pageWindow(page, last, width=4):
    """Compact pagination window: first and last page, the pages around the
    current one, and '...' markers for the gaps."""
    pages = sorted({1, last} | set(range(max(1, page - width), min(last, page + width) + 1)))
    window = []
    for p in pages:
        if window and p - window[-1] > 1:
            window.append('...')
        window.append(p)
    return window


def Front(request):
    """Landing page: paginated experiments table.

    GET parameters: all=1 lists every experiment instead of the last 100,
    old=1 reads from the archive database, page=N paginates (10 per page,
    clamped to the existing pages).
    """
    template = 'ciboulai.html'

    allXp = request.GET.get('all', False)

    olddb = request.GET.get('old', False)

    if allXp:
        query = Ciboulexp.objects.filter().order_by('-pk')
        pageH1 = 'Davai all tests'
    else:
        if olddb:
            TrueCiboulexp = Ciboulexp.objects.using('old')
        else:
            TrueCiboulexp = Ciboulexp.objects.filter().order_by('-pk')
        pkmax = TrueCiboulexp.aggregate(max_pk=Max('pk'))['max_pk'] or 0
        query = TrueCiboulexp.filter(pk__gt=pkmax - 100)

        pageH1 = 'Davai recent tests'

    countExp = query.count()
    try:
        page = int(request.GET.get('page', 1))
    except ValueError:
        page = 1
    numberPerPage = 10
    lastPage = max(1, ceil(countExp / numberPerPage))
    page = min(max(page, 1), lastPage)
    start = (page - 1) * numberPerPage
    pageExtra = ('&all=1' if allXp else '') + ('&old=1' if olddb else '')

    context = {
        'gmapReferences': GmapReference.objects.order_by('-mainCycle'),
        'ciboulexps': query[start : start + numberPerPage],
        'taskCount': Task.objects.filter().count(),
        'taskInstanceCount': TaskInstance.objects.filter().count(),
        'page': page,
        'pageList': pageWindow(page, lastPage),
        'pageExtra': pageExtra,
        'pageH1': pageH1,
        'countExp': countExp,
    }
    return render(request, template, context)


def NotesView(request):
    """All notes, most recent first."""
    template = 'ciboulaiNotes.html'
    context = {
        'notes': Note.objects.order_by('-pk'),
    }
    return render(request, template, context)


def TaskView(request, tid):
    """All instances of one task across experiments, most recent first."""
    template = 'ciboulaiTaskView.html'
    if Task.objects.filter(pk=tid).exists():
        task = Task.objects.get(pk=tid)
        tasksInstances = TaskInstance.objects.filter(taskRef=task).order_by('-pk')
        headers = ['XPID', 'Base cycle', 'User', 'Updated', 'Main Metric', 'Value', 'Status', 'More']
        context = {
            'task': task,
            'headers': headers,
            'tasksInstances': tasksInstances,
        }

        return render(request, template, context)

    else:
        raise Http404('Task does not exist')


def AllTasks(request):
    """Per-task overview: instance counters by symbol and note count.

    All counters come from two aggregate queries (per taskRef and per task
    name) instead of a N+1 loop: the page used to run ~35k queries on the
    production database and exceeded the gunicorn worker timeout.
    """

    template = 'ciboulaiAllTasks.html'
    instances_by_task = {
        s['taskRef']: s
        for s in TaskInstance.objects.values('taskRef').annotate(
            count=Count('id'),
            ok=Count('id', filter=Q(symbol='ok')),
            ko=Count('id', filter=Q(symbol='ko')),
            tc=Count('id', filter=Q(symbol='tc')),
            cr=Count('id', filter=Q(symbol='cr')),
            nc=Count('id', filter=Q(symbol='nc')),
        )
    }
    notes_by_task = Counter(Note.objects.values_list('task', flat=True))
    tasksDict = {}
    for t in Task.objects.filter():
        s = instances_by_task.get(t.pk, {})
        tasksDict[t.name] = {
            'pk': t.pk,
            'count': s.get('count', 0),
            'notes': notes_by_task.get(t.name, 0),
            'ok': s.get('ok', 0),
            'ko': s.get('ko', 0),
            'tc': s.get('tc', 0),
            'cr': s.get('cr', 0),
            'nc': s.get('nc', 0),
        }
    context = {
        'tasksDict': tasksDict,
    }
    return render(request, template, context)


def LastTaskInstances(request):
    """The 100 most recently updated task instances."""
    template = 'ciboulaiLastTaskInstances.html'
    taskInstancesList = TaskInstance.objects.order_by('-updated')[0:100]
    context = {
        'taskInstancesList': taskInstancesList,
    }
    return render(request, template, context)


def CiboulexpLightView(request, cid):
    """Detailed view of one experiment: per-task table, notes and xpinfo."""
    template = 'ciboulaiLightView.html'
    if Ciboulexp.objects.filter(pk=cid).exists():
        exp = Ciboulexp.objects.get(pk=cid)

        globalDico2 = {}
        globalSymbols = {}
        for ti in TaskInstance.objects.filter(expRef=exp):
            try:
                td = json.loads(ti.jsonTask)
            except Exception:
                td = {'error': 'error in json.loads'}

            globalDico2[ti.taskRef] = td
            globalSymbols[ti.taskRef] = ti.symbol

        headers = [
            ('update', 'timestamp of latest update of the task'),
            (
                'task',
                'identifier of the task, described by a series of attributes such as job prefix/sequence, model, kind of task, families, compiler flavours etc...',
            ),
            ('status', 'status of the task'),
            ('continuity', 'comparison to the same task of a reference experiment'),
            ('consistency', '(occasional) comparison to another task of the same experiment'),
            ('main metric', 'most relevant metric to assess test results'),
            ('value', 'value of the indicated main metric'),
            ('RSS reldiff', 'relative difference in RSS (memory)'),
        ]

        headersSolo = []

        notes = {}
        for n in Note.objects.filter(xpid=exp.xpid):
            if n.task in notes.keys():
                notes[n.task].append(n.message)
            else:
                notes[n.task] = [n.message]
        try:
            xpinfo = json.loads(exp.xpinfo)
        except Exception:
            xpinfo = {}
        xpinfoKeys = list(xpinfo.keys())
        hidden_keys = [
            'appenv_lam_details',
            'appenv_clim_details',
            'appenv_global_details',
            'commonenv_details',
        ]
        xpinfoKeys = [k for k in xpinfoKeys if k not in hidden_keys]
        xpinfoKeys.sort()
        headenv = [
            'appenv_global',
            'appenv_lam',
            'appenv_fullpos_partners',
            'appenv_clim',
            'commonenv',
            'davaienv',
        ]
        filterClick = [
            'arpege',
            'arome',
            'alaro',
            'forecast',
            'ensemble',
            'adjoint',
            '3D',
            '4D',
            'obs_op',
            'screening',
            'fullpos',
            'surfex',
            'LAM',
            'batodb',
            'minim',
            'OOPS',
            'CNT0',
        ]
        context = {
            'exp': exp,
            'xpinfo': xpinfo,
            'globalDico': globalDico2,
            'globalSymbols': globalSymbols,
            'headers': headers,
            'headersSolo': headersSolo,
            'notes': notes,
            'xpinfoKeys': xpinfoKeys,
            'headenv': headenv,
            'filterClick': filterClick,
        }

        return render(request, template, context)

    else:
        raise Http404('Page does not exist')


def getSummary(request, xpid_or_cid):
    """JSON summary of an experiment: per-symbol counts, user, reference (by xpid or pk)."""
    if request.method == 'POST':
        pass
    else:
        if Ciboulexp.objects.filter(xpid=xpid_or_cid).exists():
            exp = Ciboulexp.objects.get(xpid=xpid_or_cid)
        else:
            try:
                theid = int(xpid_or_cid)
                exp = Ciboulexp.objects.get(pk=theid)
            except Exception:
                return JsonResponse({'message': f'Ciboulexp {xpid_or_cid} do no exists'})
        summary = {
            'id': exp.pk,
            'updated': exp.updated,
            'message': 'OK',
            'summary': exp.jsonSummary,
            'user': exp.user,
            'reference': exp.reference.xpid if exp.reference else None,
            'xpid': exp.xpid,
        }
        return JsonResponse(summary)


def updateSymbols(request, xpid_or_cid):
    """Recompute the status symbol of every task of an experiment (by xpid or pk)."""
    if request.method == 'POST':
        pass
    else:
        if Ciboulexp.objects.filter(xpid=xpid_or_cid).exists():
            exp = Ciboulexp.objects.get(xpid=xpid_or_cid)
        else:
            try:
                theid = int(xpid_or_cid)
                exp = Ciboulexp.objects.get(pk=theid)
            except Exception:
                return JsonResponse({'message': f'Ciboulexp {xpid_or_cid} do no exists'})
        for ti in TaskInstance.objects.filter(expRef=exp):
            ti.updateSymbol()
        return JsonResponse({'message': 'done'})


def updateAllSymbols(request, index):
    """Maintenance endpoint: recompute symbols for the pk window [100*(index-1), 100*index)
    and delete pre-2000 experiments left without task instances."""
    if request.method == 'POST':
        pass
    else:
        count = 0
        countRm = 0
        start = (index - 1) * 100
        end = index * 100
        for exp in Ciboulexp.objects.filter():
            tis = TaskInstance.objects.filter(expRef=exp)
            if tis.count() == 0 and exp.pk < 2000:
                countRm += 1
                exp.delete()
                continue
            if (exp.pk < end) and (exp.pk >= start):
                count += 1
                for ti in TaskInstance.objects.filter(expRef=exp):
                    ti.updateSymbol()
        return JsonResponse({'message': f'{count} exp updated, {countRm} exp deleted'})


def addNote(request):
    """Attach a note to a task of an experiment (xpid, task, message in GET)."""
    if request.method == 'POST':
        pass
    else:
        xpid = str(request.GET.get('xpid', None))
        task = str(request.GET.get('task', None))
        message = str(request.GET.get('message', None))
        Note.objects.create(xpid=xpid, task=task, message=message).save()

        return JsonResponse({'message': 'la note a été correctement ajoutée!'})


def ajaxXpids(request):
    """JSON list of all (xpid, pk), for the search autocompletion."""
    if request.method == 'POST':
        pass
    else:
        return JsonResponse(
            list(Ciboulexp.objects.filter().order_by('-xpid').values('xpid', 'pk')), safe=False
        )


def ajaxLoadModal(request):
    """HTML fragments of one task instance, for the detail modal."""
    if request.method == 'POST':
        pass
    else:
        message = ''
        error = ''
        data = {}
        reponse = {}
        ciboulexpId = str(request.GET.get('ciboulexpId', None))
        taskmodalId = int(request.GET.get('modalId', None))

        if Ciboulexp.objects.filter(pk=ciboulexpId).exists():
            exp = Ciboulexp.objects.get(pk=ciboulexpId)
            try:
                ti = list(TaskInstance.objects.filter(expRef=exp))[taskmodalId - 1]
                data = json.loads(ti.jsonTask)
                message = 'OK'

            except Exception:
                error = 'error in ajaxLoadModal json.loads'
            for k in ['itself', 'continuity', 'consistency']:
                skipData = (
                    (k == 'consistency')
                    and (k in data.keys())
                    and ('comparisonStatus' in data[k].keys())
                    and ('symbol' in data[k]['comparisonStatus'].keys())
                    and (data[k]['comparisonStatus']['symbol'] == '0')
                )
                if k in data.keys() and not skipData:
                    reponse[k] = prettyJson3(data[k])

        else:
            error = 'Error, requested xpid do not exists. It should never happend'

        return JsonResponse(
            {
                'message': message,
                'reponse': reponse,
                'error': error,
            }
        )


@csrf_exempt
def api(request):
    """Ingest endpoint for the DAVAI harness (token-protected POST).

    Form fields: xpid, jsonData, type and a token matching DAVAI_POST_PWD.
    type='xpinfo' registers or resets an experiment, type='task' (also
    'taskinfo'/'statictaskinfo') adds or merges task documents. See
    docs/api.rst for the exact payloads.
    """
    rc = -1
    message = ''
    if request.method == 'POST':
        xpid = str(request.POST.get('xpid', None))
        jsonData = str(request.POST.get('jsonData', None))
        type = str(request.POST.get('type', None))
        pwd = request.POST.get('token', None)
        if pwd and os.getenv('DAVAI_POST_PWD') and pwd == os.getenv('DAVAI_POST_PWD'):
            message += 'Token is OK!'
        else:
            message += 'ERROR: Token is not present or wrong, Ciboulai feeding refused. Please provide a valid token.\n'
            rc = 1
            return JsonResponse(
                {
                    'returnCode': rc,
                    'message': message,
                }
            )

        if type == 'xpinfo':
            # check if jsonData seems ok
            jsonDict = json.loads(jsonData)
            if 'xpinfo' not in jsonDict:
                rc = 1
                message += 'The json provided do not contains xpinfo key'
            else:
                returnDict = updateCiboulexp(jsonDict.get('xpinfo'), fromFile=False)
                rc = returnDict.get('rc')
                message += returnDict.get('message')
                message += 'XPID: %s' % returnDict.get('xpid')

        elif type in ['taskinfo', 'task', 'statictaskinfo']:
            if Ciboulexp.objects.filter(xpid=xpid).exists():
                exp = Ciboulexp.objects.get(xpid=xpid)
                taskDico = json.loads(jsonData)
                for task in taskDico.keys():
                    if not Task.objects.filter(name=task).exists():
                        Task.objects.create(name=task).save()
                    taskRef = Task.objects.get(name=task)

                    if TaskInstance.objects.filter(expRef=exp, taskRef=taskRef).exists():
                        ti = TaskInstance.objects.get(expRef=exp, taskRef=taskRef)
                        if 'itself' in taskDico[task].keys():
                            ti.jsonTask = json.dumps(taskDico[task])
                        else:
                            # in this case we just wants to update the dict
                            update = json.loads(ti.jsonTask)
                            update.update(taskDico[task])
                            ti.jsonTask = json.dumps(update)
                        message += """The task %s on xpid %s has successfully
                        been updated into ciboulaï database!\n""" % (task, xpid)
                        ti.save()
                    else:
                        ti = TaskInstance.objects.create(
                            expRef=exp, taskRef=taskRef, jsonTask=json.dumps(taskDico[task])
                        )
                        ti.save()
                        message += (
                            'The task %s on xpid %s has successfully been created into ciboulaï database!'
                            % (task, xpid)
                        )
                    ti.updateSymbol()
                exp.save()
                rc = 0

            else:
                rc = 1
                message += (
                    "The XPID %s do not exists. You need to call xpinfo task first with type='xpinfo'"
                    % (xpid)
                )

        else:
            rc = -2
            message += "Type (3 argument) must be 'xpinfo' or 'task'"

    else:
        rc = -1
        message += 'This url only accepts POST and not GET: fail! '

    return JsonResponse(
        {
            'returnCode': rc,
            'message': message,
        }
    )


# objects that the admin API accepts to filter and delete
ADMIN_OBJECTS = {
    'ciboulexp': Ciboulexp,
    'taskinstance': TaskInstance,
    'note': Note,
}

# objects with no row in their main relation, for the --void option
ADMIN_VOID = {
    'ciboulexp': Q(taskinstance__isnull=True),
}


def adminAuth(request):
    """Return the user posted in the request when it is an active staff member, else None."""
    user = authenticate(
        request,
        username=request.POST.get('user', ''),
        password=request.POST.get('password', ''),
    )
    if user is None or not user.is_staff:
        return None
    return user


@csrf_exempt
def adminFilter(request):
    """Admin API: pks of a whitelisted object matching an ORM query.

    POST fields: user, password (Django staff account), object (one of
    ADMIN_OBJECTS), query (a JSON object of ORM lookups, e.g.
    {"xpid__startswith": "dv-0034"}) and void=1 to keep only objects with
    no row in their main relation (ciboulexp: experiments without any
    task instance; combines with query). Used by the ciboulai-admin CLI.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'this url only accepts POST'}, status=405)
    if adminAuth(request) is None:
        return JsonResponse({'error': 'invalid credentials or not a staff user'}, status=403)
    name = request.POST.get('object', '')
    model = ADMIN_OBJECTS.get(name)
    if model is None:
        return JsonResponse(
            {'error': f'unknown object {name!r}, allowed: {", ".join(ADMIN_OBJECTS)}'}, status=400
        )
    try:
        query = json.loads(request.POST.get('query', '{}'))
    except ValueError:
        query = None
    if not isinstance(query, dict):
        return JsonResponse({'error': 'query must be a JSON object of ORM lookups'}, status=400)
    void = request.POST.get('void', '') in ('1', 'true')
    if void and name not in ADMIN_VOID:
        return JsonResponse(
            {'error': f'--void is not supported for {name!r} (only: {", ".join(ADMIN_VOID)})'},
            status=400,
        )
    try:
        queryset = model.objects.filter(**query)
        if void:
            queryset = queryset.filter(ADMIN_VOID[name])
        pks = list(queryset.values_list('pk', flat=True))
    except Exception as e:
        return JsonResponse({'error': f'invalid query: {e}'}, status=400)
    return JsonResponse({'message': 'OK', 'object': name, 'count': len(pks), 'pks': pks})


@csrf_exempt
def adminDelete(request):
    """Admin API: delete rows of a whitelisted object by pk (with cascade).

    POST fields: user, password (Django staff account allowed to delete the
    object), object, ids (a JSON list of pks) and confirm=yes. Used by the
    ciboulai-admin CLI, which asks for the confirmation on its side first.
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'this url only accepts POST'}, status=405)
    user = adminAuth(request)
    if user is None:
        return JsonResponse({'error': 'invalid credentials or not a staff user'}, status=403)
    name = request.POST.get('object', '')
    model = ADMIN_OBJECTS.get(name)
    if model is None:
        return JsonResponse(
            {'error': f'unknown object {name!r}, allowed: {", ".join(ADMIN_OBJECTS)}'}, status=400
        )
    if not user.has_perm(f'ciboulai.delete_{model._meta.model_name}'):
        return JsonResponse(
            {'error': f'you are not allowed to delete {name} (missing permission)'}, status=403
        )
    try:
        ids = json.loads(request.POST.get('ids', ''))
    except ValueError:
        ids = None
    if not isinstance(ids, list) or not all(isinstance(i, int) and not isinstance(i, bool) for i in ids):
        return JsonResponse({'error': 'ids must be a JSON list of integers'}, status=400)
    if request.POST.get('confirm') != 'yes':
        return JsonResponse({'error': 'missing confirm=yes: nothing has been deleted'}, status=400)
    with transaction.atomic():
        deleted, detail = model.objects.filter(pk__in=ids).delete()
    return JsonResponse({'message': 'OK', 'object': name, 'deleted': deleted, 'detail': detail})
