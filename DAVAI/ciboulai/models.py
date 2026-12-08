import json

from django.db import models


class Ciboulexp(models.Model):
    """One DAVAI experiment, identified by its XPID.

    ``xpinfo`` stores the experiment declaration posted by the harness,
    ``reference`` the experiment it is compared to (continuity), and
    ``reference_path`` a free-text reference (e.g. a path) kept when the
    reference experiment is not registered in the database.
    """

    user = models.CharField(max_length=200, unique=False, default='UNDEF')
    xpid = models.CharField(max_length=200, unique=False, default='UNDEF')
    json = models.TextField(blank=True)
    xpinfo = models.TextField(blank=True)
    summary = models.TextField(blank=True)
    reference = models.ForeignKey('Ciboulexp', blank=True, on_delete=models.CASCADE, null=True)
    reference_path = models.TextField(blank=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.xpid

    class Meta:
        db_table = 'main_ciboulexp'

    @property
    def symbolSummary_ok(self):
        return self.symbolSummary('ok')

    @property
    def symbolSummary_ko(self):
        return self.symbolSummary('ko')

    @property
    def symbolSummary_cr(self):
        return self.symbolSummary('cr')

    @property
    def symbolSummary_tc(self):
        return self.symbolSummary('tc')

    @property
    def symbolSummary_se(self):
        return self.symbolSummary('se')

    @property
    def symbolSummary_nc(self):
        return self.symbolSummary('nc')

    @property
    def symbolSummary_pd(self):
        return self.symbolSummary('pd')

    @property
    def jsonSummary(self):
        """Per-symbol counts of the experiment task instances."""

        total = TaskInstance.objects.filter(expRef=self)
        totalCount = total.count()
        ans = {'sum': totalCount, 'ok': 0, 'ko': 0, 'cr': 0, 'tc': 0, 'se': 0, 'nc': 0, 'pd': 0}

        for t in total:
            ans[t.symbol] += 1
        return ans

    def symbolSummary(self, code='ok'):
        """HTML <td> cell: count and percentage for one symbol, colored per status."""

        cssClass = ''
        count = TaskInstance.objects.filter(expRef=self, symbol=code).count()
        total = TaskInstance.objects.filter(expRef=self).count()
        if count > 0:
            if code == 'ko':
                cssClass = 'table-danger'
            elif code == 'cr' or code == 'tc' or code == 'se':
                cssClass = 'table-warning'
            elif code == 'ok':
                cssClass = 'table-success'
        if total > 1:
            stri = f"<td class='align-middle {cssClass}'>{count} <small>({count / float(total):.1%})</small></td>"
        else:
            stri = f"<td class='align-middle {cssClass}'>{count} <small>({0:.1%})</small></td>"

        return stri


class Task(models.Model):
    """A test task, unique by name; instantiated once per experiment."""

    name = models.CharField(max_length=200, unique=True, default='UNDEF')

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'main_task'


# translation of DAVAI status symbols to the codes stored in the database
symbolToCode = {
    'OK': 'ok',
    'KO': 'ko',
    'F': 'ko',
    '?': 'tc',
    '!': 'se',  # scripting error
    'IF': 'se',  # scripting error
    '+': 'tc',
    'X': 'cr',
    'X=R': 'cr',
    'X:R?': 'cr',
    '0': 'nc',
    '-': 'nc',
    'E!': 'tc',
}


def getOrValue(dico, argList, val):
    """get value in dict or return default val"""
    buf = dico
    for item in argList:
        try:
            buf = buf[item]
        except Exception:
            return val
    return buf


class TaskInstance(models.Model):
    """The result of one task of one experiment; unique per (task, experiment).

    ``jsonTask`` stores the raw task document posted by the harness;
    ``symbol`` is derived from it by updateSymbol().
    """

    taskRef = models.ForeignKey('Task', blank=True, on_delete=models.CASCADE, null=True)
    jsonTask = models.TextField(blank=True)
    expRef = models.ForeignKey('Ciboulexp', blank=True, on_delete=models.CASCADE, null=True)
    symbol = models.CharField(max_length=3, default='pd')
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'main_taskinstance'
        unique_together = (
            'taskRef',
            'expRef',
        )
        # covering indexes: symbol counters must not read the huge jsonTask
        # rows of the 2+ GB sqlite file
        indexes = [
            models.Index(fields=['taskRef', 'symbol']),
            models.Index(fields=['expRef', 'symbol']),
        ]

    def __str__(self):
        return self.taskRef.name + ' : ' + self.expRef.xpid

    def updateSymbol(self):
        """Recompute the stored symbol from the task document.

        Direct status when it is not 'E'; when the task needs expertise,
        derive from the continuity/consistency comparison statuses with
        precedence KO > ? (tc) > ! (se) > OK, anything else is 'nc'.
        Any parse error leaves the symbol 'pd' (pending).
        """

        j = json.loads(self.jsonTask)
        sym = 'pd'
        try:
            if j['itself']['Status']['symbol'] != 'E':
                sym = symbolToCode[j['itself']['Status']['symbol']]
            else:
                if j.get('continuity') is None or j.get('consistency') is None:
                    sym = 'tc'
                else:
                    if j['continuity'].get('comparisonStatus') is None:
                        sym = 'tc'
                    else:
                        symbols = [
                            getOrValue(j, ['continuity', 'comparisonStatus', 'symbol'], None),
                            getOrValue(j, ['consistency', 'comparisonStatus', 'symbol'], None),
                        ]
                        if 'KO' in symbols:
                            sym = 'ko'
                        elif '?' in symbols:
                            sym = 'tc'
                        elif '!' in symbols:
                            sym = 'se'
                        elif 'OK' in symbols:
                            sym = 'ok'
                        else:
                            sym = 'nc'
        except Exception:
            pass
        self.symbol = sym
        self.save()


class GmapReference(models.Model):
    """Reference experiment of a model cycle, shown on the landing page."""

    ciboulexp = models.ForeignKey('Ciboulexp', blank=True, on_delete=models.CASCADE, null=True)
    mainCycle = models.CharField(max_length=200, unique=False, default='UNDEF')

    class Meta:
        db_table = 'main_gmapreference'


class Note(models.Model):
    """Free-text note attached to a task of an experiment."""

    xpid = models.CharField(max_length=200, unique=False, default='UNDEF')
    task = models.CharField(max_length=200, unique=False, default='UNDEF')
    message = models.TextField(blank=True)

    class Meta:
        db_table = 'main_note'
