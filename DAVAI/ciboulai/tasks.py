import json

from .models import Ciboulexp, TaskInstance


def updateCiboulexp(confDict, fromFile=False):
    """Register or reset the experiment described by an xpinfo document.

    Creating a new XPID inserts a Ciboulexp; re-posting an existing one
    resets it: xpinfo is replaced and its task instances are deleted.
    A ref_xpid present in confDict links the experiment to its reference.
    Returns {'xpid', 'message', 'rc'} with rc=0 on success.
    """

    suppr = ''
    message = ''
    rc = -2
    if fromFile:
        confDict['xpid'] = '%s@file' % (confDict.get('xpid'))

    else:
        if Ciboulexp.objects.filter(xpid=confDict.get('xpid')).exists():
            xp = Ciboulexp.objects.get(xpid=confDict.get('xpid'))
            xp.xpid = confDict.get('xpid')
            xp.user = confDict.get('user')
            xp.json = json.dumps({})
            xp.xpinfo = json.dumps(confDict)
            xp.summary = ''
            if confDict.get('ref_xpid'):
                if Ciboulexp.objects.filter(xpid=confDict.get('ref_xpid')).exists():
                    xp.reference = Ciboulexp.objects.get(xpid=confDict.get('ref_xpid'))
            else:
                xp.reference = None
            xp.save()
            TaskInstance.objects.filter(expRef=xp).delete()
            suppr = '(the existing ciboulExp with the same XPID has been reset). '
            message = 'ciboulexp update succeed !%s ' % (suppr)
            rc = 0
        else:
            try:
                xp = Ciboulexp.objects.create(
                    xpid=confDict.get('xpid'),
                    user=confDict.get('user'),
                    xpinfo=json.dumps(confDict),
                    json=json.dumps({}),
                    summary='',
                )
                if Ciboulexp.objects.filter(xpid=confDict.get('ref_xpid')).exists():
                    xp.reference = Ciboulexp.objects.get(xpid=confDict.get('ref_xpid'))
                xp.save()
                rc = 0
                message = 'ciboulexp creation succeed !%s ' % (suppr)

            except Exception as e:
                message = 'ciboulexp creation failed : %s ' % e
                rc = -9

    return {'xpid': confDict['xpid'], 'message': message, 'rc': rc}
