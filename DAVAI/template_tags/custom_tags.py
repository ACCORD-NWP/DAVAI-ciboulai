"""Template filters and HTML renderers for the ciboulai pages.

Filters declared with @register.filter are called from the templates on
task documents (jsonTask) or xpinfo fragments. Many accept either a dict
or a JSON string depending on where the value comes from, hence the
hasattr(...) guards; templates render their return values with |safe.
"""

import json
import random
import string

from django.template.defaulttags import register
from django.utils.encoding import uri_to_iri


def randomString(stringLength=10):
    """Generate a random string of fixed length"""
    letters = string.ascii_lowercase
    return ''.join(random.choice(letters) for i in range(stringLength))


statusSymbolToColor = {
    'E': 'outline-success',
    'E!': 'outline-warning',
    'X': 'outline-danger',
    'X=R': 'outline-danger',
    'X:R?': 'outline-danger',
    None: 'outline-danger',
}

compStatusSymbolToColor = {
    'OK': 'success',
    'KO': 'danger',
    '!': 'orange',
    '?': 'warning',
    '+': 'warning',
    '0': 'secondary',
    '-': 'secondary',
}


@register.filter
def leadExpertItselfValue(dictionary):
    """Main metrics of the lead expert, from the 'itself' section of a task."""
    dico = json.loads(dictionary)
    c = dico.get('continuity')
    if c:
        lE = c.get('leadExpert')
        if lE:
            it = dico.get('itself')
            if it:
                r = it.get(lE)
                if r:
                    return dictToString2(r)


@register.filter
def base_cycle(dictionary):
    """Base cycle of an experiment, extracted from its commonenv (str or dict)."""
    t = str(type(dictionary))
    if 'str' in t:
        try:
            d = json.loads(dictionary)
        except Exception:
            return 'ERROR get item, json load'
        if hasattr(d, 'keys'):
            commonenv = d.get('commonenv')
            if commonenv:
                return commonenv.split('uenv:')[-1].split('.')[0]
            else:
                return ' -- '
        else:
            return 'ERROR get item'
    elif 'dict' in t:
        commonenv = dictionary.get('commonenv')
        if commonenv:
            return commonenv.split('uenv:')[-1].split('.')[0]
        return ' -- '
    else:
        return 'none'


@register.filter
def dateUpdate(stri):
    if stri:
        return '<br>'.join(stri.split('T'))
    else:
        return '?'


@register.filter
def dateItself(di):
    """Last update date of a task, from the 'itself' section."""

    try:
        date = json.loads(di).get('itself').get('Updated')
    except Exception:
        date = 'Problem occured in the json'
    return date


@register.filter
def status_btn(dictionary, stri):
    """Status button opening the detail modal; stri is a unique id suffix."""
    if hasattr(dictionary, 'get'):
        return (
            "<span><button data-tabid='1' id='sClickDetail_%s' data-toggle='tooltip' data-placement='top' title='' data-original-title='%s' class='ajaxClickDetail btn btn-%s'>%s</button></span>"
            % (
                stri,
                dictionary.get('text').replace('"', '`').replace("'", '`'),
                statusSymbolToColor.get(dictionary.get('symbol')),
                dictionary.get('short'),
            )
        )
    else:
        return (
            "<button data-tabid='1' id='sClickDetail_%s' data-toggle='tooltip' data-placement='top' title='' data-original-title='%s' class='ajaxClickDetail btn btn-%s'>%s</button>"
            % (stri, dictionary, 'outline-danger', 'Expertise failed')
        )


@register.filter
def compStatus_btn(dictionary, stri):
    """Comparison status button (always visible)."""
    if hasattr(dictionary, 'get'):
        return (
            "<span><button id='clickDetail_%s' data-tabid='2' data-toggle='tooltip' data-placement='top' title='' data-original-title='%s' class='ajaxClickDetail btn btn-%s'>%s</button></span>"
            % (
                stri,
                str(dictionary.get('text').replace('"', '`').replace("'", '`')),
                compStatusSymbolToColor.get(dictionary.get('symbol')),
                dictionary.get('short'),
            )
        )
    else:
        return (
            "<span><button id='clickDetail_%s' data-tabid='2'  data-toggle='tooltip' data-placement='top' title='' data-original-title='%s' class='ajaxClickDetail btn btn-%s'>%s</button></span>"
            % (stri, 'Comparison is not available', 'outline', ' --- ')
        )


@register.filter
def compStatusOrVoid_btn(dictionary, stri):
    """Comparison status button, empty when the comparison is not conclusive (symbol '0')."""
    if hasattr(dictionary, 'get'):
        if dictionary.get('symbol') == '0':
            return ''
        else:
            return (
                "<span><button data-tabid='3' id='clickDetail_%s' data-toggle='tooltip' data-placement='top' title='' data-original-title='%s' class='ajaxClickDetail btn btn-%s'>%s</button></span>"
                % (
                    stri,
                    str(dictionary.get('text').replace('"', '`').replace("'", '`')),
                    compStatusSymbolToColor.get(dictionary.get('symbol')),
                    dictionary.get('short'),
                )
            )
    else:
        return (
            "<span><button data-tabid='3' id='clickDetail_%s' data-toggle='tooltip' data-placement='top' title='' data-original-title='%s' class='ajaxClickDetail btn btn-%s'>%s</button></span>"
            % (stri, 'Comparison is not available', 'outline', ' --- ')
        )


@register.filter
def leadExpertDescription(dictionary):
    """Name of the main metric assessed by the lead expert."""
    if hasattr(dictionary, 'get'):
        lead = dictionary.get('leadExpert')
        leadDict = dictionary.get(lead)
        if hasattr(leadDict, 'get'):
            return leadDict.get('mainMetrics')
        else:
            return ' - '

    else:
        return ' --- '


@register.filter
def leadExpertValue(dictionary):
    """Value of the main metric assessed by the lead expert."""
    if hasattr(dictionary, 'get'):
        lead = dictionary.get('leadExpert')
        leadDict = dictionary.get(lead)

        if hasattr(leadDict, 'get'):
            mm = leadDict.get('mainMetrics')
            return leadDict.get(mm)
        else:
            return ' - '

    else:
        return ' --- '


@register.filter
def getDrHookRelDiff(dictionary, key):
    """DrHook relative difference, colored by sign (info if negative, danger else)."""
    if hasattr(dictionary, 'get'):
        val = dictionary.get(key)
        if hasattr(val, 'startswith'):
            if val.startswith('-'):
                color = 'info'
            else:
                color = 'danger'
            return "<p class='text-%s'>%s</p>" % (color, val)
        else:
            return 'problem %s' % (val)

    else:
        return ' --- '


@register.filter
def note_btn(dictionary, key):
    """Popover button listing the notes attached to one task."""
    if key in dictionary.keys():
        stri = ''
        for v in dictionary.get(key):
            stri += """<a  class='btn btn-outline-primary' data-toggle='popover' role='button'  data-trigger='focus' tabindex='0' data-placement='top' title='' data-content="{popover}" data-html='true' data-original-title=''><i class='fas fa-fw fa-sticky-note'></i>{message}</a>""".format(
                popover=v.replace('\n', '<br>').replace('"', "'"), message='Notes sur cette tâche'
            )
        return stri
    else:
        return ''


@register.filter
def get_item(dictionary, key):
    """Dictionary access on a dict or a JSON string; 'none' for anything else."""
    t = str(type(dictionary))
    if 'str' in t:
        try:
            d = json.loads(dictionary)
        except Exception:
            return 'ERROR get item, json load'
        if hasattr(d, 'keys'):
            return d.get(key)
        else:
            return 'ERROR get item'
    elif 'dict' in t:
        return dictionary.get(key)
    else:
        return 'none'


@register.filter
def get_itemdetails(dictionary, key):
    """Same as get_item for the '<key>_details' companion sections."""

    t = str(type(dictionary))
    if 'str' in t:
        try:
            d = json.loads(dictionary)
        except Exception:
            return 'ERROR get item, json load'
        if hasattr(d, 'keys'):
            return d.get(key + '_details')
        else:
            return 'ERROR get item'
    elif 'dict' in t:
        return dictionary.get(key + '_details')
    else:
        return 'none'


@register.filter
def prettyJson3(dictionary):
    """Render a task sub-document as bootstrap accordion cards.

    Returns (html, svgDatas): the caller injects the spectral-norms data
    separately into the d3 graph placeholders (id svgid_*).
    """
    svgDatas = {}
    tableStri = "<div id='accordion'>"
    if hasattr(dictionary, 'keys'):
        tableStri += "<div class='card'>"
        for table in sorted(dictionary.keys()):
            headId = randomString(10)
            colId = randomString(10)
            collapsible = f"<div class='card-header' id='{headId}'>"
            collapsible += f"<h5 class='mb-0'><button class='btn btn-link' data-toggle='collapse' data-target='#{colId}' aria-expanded='false' aria-controls='{colId}'>{table}</button></h5></div>"
            collapsible += (
                f"<div id='{colId}' class='collapse' aria-labelledby='{headId}' data-parent='#accordion'>"
            )
            if hasattr(dictionary[table], 'keys'):
                stri = ''
                for col in sorted(dictionary[table].keys()):
                    littleSize = 'col-lg-2'
                    bigSize = 'col-lg-10'
                    if col == 'Spectral norms evolution graph (SVG)':
                        littleSize = 'col-lg-12'
                        bigSize = 'col-lg-12'
                    stri += "<div class='row'>"
                    stri += f"<div class='{littleSize}'>{col}</div>"

                    if col == 'Jo-Tables':
                        bigSize = 'col-lg-12'
                        stri += f"<div class='{bigSize}'>{dictToJotables(dictionary[table][col], itself=True)}</div>"
                    elif col == 'All comparisons':
                        bigSize = 'col-lg-12'
                        stri += f"<div class='{bigSize}'>{dictToJotables(dictionary[table][col], itself=False)}</div>"
                    elif 'Observation' in col or 'Differences in obs counts' in col:
                        bigSize = 'col-lg-12'
                        if isinstance(dictionary[table][col], dict):
                            stri += f"<div class='{bigSize}'>{dictToObsCount(dictionary[table][col])}</div>"
                        else:
                            stri += f"<div class='{bigSize}'>{dictionary[table][col]}</div>"

                    elif col == 'Task listing uri(s)' or col == 'Compare listings at uri(s)':
                        bigSize = 'col-lg-12'
                        stri += f"<div class='{bigSize}'>{dictToDiffBtn(dictionary[table][col])}</div>"
                    elif col == 'Last step with spectral norms':
                        bigSize = 'col-lg-12'
                        stri += f"<div class='{bigSize}'>{dictToNorms(dictionary[table][col])}</div>"
                    elif col == 'Table of diverging digits':
                        bigSize = 'col-lg-12'
                        # add id to store svg graph
                        stri += f"<div id='svgid_{colId}'></div>"
                        svgDatas[colId] = dictionary[table][col]
                    else:
                        if hasattr(dictionary[table][col], 'keys'):
                            stri += f"<div class='{bigSize}'>{dictToString(dictionary[table][col])}</div>"
                        elif hasattr(dictionary[table][col], 'append'):
                            stri += f"<div class='{bigSize}'>{listToString(dictionary[table][col])}</div>"
                        else:
                            stri += f"<div class='{bigSize}'>{dictionary[table][col]}</div>"
                    stri += '</div>'
                collapsible += f"<div class='card-body'>{stri}<br><br></div></div>"
                tableStri += collapsible
            else:
                stri = ''
                stri += "<div class='row'>"
                stri += "<div class='{}'>{}</div>".format('col-lg-12', table)
                stri += "<div class='{}'>{}</div>".format('col-lg-12', dictionary[table])
                stri += '</div>'
                collapsible += f"<div class='card-body'>{stri}<br><br></div></div>"
                tableStri += collapsible
        tableStri += '</div>'
    tableStri += '</div>'
    return tableStri, svgDatas


def dictToString(dict):
    stri = '<ul>'
    for k in sorted(dict.keys()):
        if hasattr(dict[k], 'keys'):
            stri += '<li>%s : %s </li>' % (k, dictToString(dict[k]))
        elif hasattr(dict[k], 'append'):
            stri += '<li>%s : %s</li>' % (k, listToString(dict[k]))
        else:
            stri += '<li>%s : %s </li>' % (k, dict[k])
    stri += '</ul>'
    return stri


def dictToString2(dict):
    stri = ''
    for k in sorted(dict.keys()):
        if hasattr(dict[k], 'keys'):
            stri += '%s : %s\n' % (k, dictToString2(dict[k]))
        elif hasattr(dict[k], 'append'):
            stri += '%s : %s\n' % (k, listToString(dict[k]))
        else:
            stri += '%s : %s\n' % (k, dict[k])
    return stri


def floatToColor(i):
    if i > 0:
        return 'table-danger'
    elif i < 0:
        return 'table-success'


def dictToDiffBtn(input):
    """Listing uri(s) as link buttons: ref/test pair, single list or cached uri."""
    stri = '<table>'
    if hasattr(input, 'keys'):
        # 2 listings
        for xp in ['ref', 'test']:
            stri += f"<tr><td><span class='badge bg-light'>{xp}</span></td></tr>"
            for item in input.get(xp):
                stri += f'<tr><td><li><code>{item}</code></li></td></tr>'
    elif hasattr(input, 'append'):
        for item in input:
            stri += f'<tr><td><li><code>{uri_to_iri(item)}</code></li></td></tr>'
    else:
        # 1 listing
        url = 'undef'
        urlCache = 'undef'
        for item in input:
            if 'hendrix' in item:
                url = 'ftp://' + item.split('@')[1]
            elif 'scratch' in item:
                urlCache = item
        if url == 'undef':
            stri = f'<tr><td>Listing cache: <code>{uri_to_iri(urlCache)}</code></td></tr>'
        else:
            stri = f'<tr><td>Listing : <code>{uri_to_iri(url)}</code><br>cache: <code>{uri_to_iri(urlCache)}</code></td></tr>'

    stri += '</table>'
    return stri


def dictToNorms(dict):
    """Spectral norms table (field name, min, max, avg) per norm type."""
    stri = ''
    for normtype in dict.keys() - ['step']:
        stri += f"<div class='row'>{normtype}<table class='table table-hover customTables'>"
        stri += '<thead><tr><th>field name</th><th>min</th><th>max</th><th>avg</th></tr></thead><tbody>'
        for field in dict[normtype].keys():
            if hasattr(dict[normtype][field], 'keys'):
                stri += '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                    field,
                    dict[normtype][field].get('minimum'),
                    dict[normtype][field].get('maximum'),
                    dict[normtype][field].get('average'),
                )
            else:
                stri += '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                    field, '-', '-', dict[normtype][field]
                )

        stri += '</tbody></table></div>'
    return stri


def dictToJotables(dict, itself=True):
    """Jo-tables: observation-use statistics per obstype/sensor/var, for the
    experiment itself or as xp/ref comparison with colored relative diffs."""
    stri = ''
    for step in dict.keys():
        stri += f"<div class='row'>{step}<table class='table table-hover customTables'>"
        if itself:
            stri += '<thead><tr><th>obstype</th><th>sensor</th><th>var</th><th>jo/n</th><th>jo</th><th>n</th></tr></thead><tbody>'
        else:
            stri += '<thead><tr><th>obstype</th><th>sensor</th><th>var</th><th>reldiff jo/n</th><th>jo/n (xp)</th><th>jo/n (ref)</th><th>reldiff n</th> <th>n (xp)</th><th>n (ref)</th></tr></thead><tbody>'
        for obstype in dict[step].keys():
            for sensor in dict[step][obstype].keys():
                if 'n' not in dict[step][obstype][sensor].keys():
                    for var in dict[step][obstype][sensor].keys():
                        if itself:
                            stri += '<tr><th>{}</th><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                                obstype,
                                sensor,
                                var,
                                dict[step][obstype][sensor][var].get('jo/n'),
                                dict[step][obstype][sensor][var].get('jo'),
                                dict[step][obstype][sensor][var].get('n'),
                            )
                        else:
                            stri += "<tr><th>{}</th><td>{}</td><td>{}</td><td class='{}'>{}</td><td>{}</td><td>{}</td><td class='{}'>{}</td><td>{}</td><td>{}</td></tr>".format(
                                obstype,
                                sensor,
                                var,
                                floatToColor(dict[step][obstype][sensor][var].get('jo/n').get('reldiff')),
                                format(dict[step][obstype][sensor][var].get('jo/n').get('reldiff'), '.3E'),
                                dict[step][obstype][sensor][var].get('jo/nxp'),
                                dict[step][obstype][sensor][var].get('jo/nref'),
                                floatToColor(-dict[step][obstype][sensor][var].get('n').get('reldiff')),
                                format(dict[step][obstype][sensor][var].get('n').get('reldiff'), '.3E'),
                                dict[step][obstype][sensor][var].get('nxp'),
                                dict[step][obstype][sensor][var].get('nref'),
                            )
                else:
                    if itself:
                        stri += '<tr><th>{}</th><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                            obstype,
                            sensor,
                            '-',
                            dict[step][obstype][sensor].get('jo/n'),
                            dict[step][obstype][sensor].get('jo'),
                            dict[step][obstype][sensor].get('n'),
                        )
                    else:
                        stri += "<tr><th>{}</th><td>{}</td><td>{}</td><td class='{}'>{}</td><td>{}</td><td>{}</td><td class='{}'>{}</td><td>{}</td><td>{}</td></tr>".format(
                            obstype,
                            sensor,
                            '-',
                            floatToColor(dict[step][obstype][sensor][var].get('jo/n').get('reldiff')),
                            format(dict[step][obstype][sensor][var].get('jo/n').get('reldiff'), '.3E'),
                            dict[step][obstype][sensor][var].get('jo/nxp'),
                            dict[step][obstype][sensor][var].get('jo/nref'),
                            floatToColor(-dict[step][obstype][sensor][var].get('n').get('reldiff')),
                            format(dict[step][obstype][sensor][var].get('n').get('reldiff'), '.3E'),
                            dict[step][obstype][sensor][var].get('nxp'),
                            dict[step][obstype][sensor][var].get('nref'),
                        )

        stri += '</tbody></table></div>'
    return stri


def dictToObsCount(dico):
    """Observation counts table per obstype/odbbase/subobstype."""
    stri = "<table class='table table-hover customTables'>"
    stri += '<thead><tr><th>obstype</th><th>odbbase</th><th>subobstype</th><th>count</th></tr></thead><tbody>'
    for obstype in dico.keys():
        varList = list(dico[obstype].keys())
        total = dico[obstype]['Total']
        varList.remove('Number of Pools')
        varList.remove('Total')
        if len(varList) == 0:
            odbbases = ['-']
        else:
            odbbases = varList

        for odbbase in odbbases:
            if odbbase not in dico[obstype]:
                if int(total) > 0:
                    stri += '<tr><th>{}</th><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
                        obstype, odbbase, ' - ', total
                    )
            else:
                subobstypes = list(dico[obstype][odbbase].keys())
                for subobstype in subobstypes:
                    if subobstype.startswith('observations') or subobstype.startswith('SubTotal'):
                        continue
                    if int(dico[obstype][odbbase][subobstype]) > 0:
                        stri += f'<tr><th>{obstype}</th><td>{odbbase}</td><td>{subobstype}</td><td>{dico[obstype][odbbase][subobstype]}</td></tr>'

    stri += '</tbody></table></div>'
    return stri


def listToString(list):
    """HTML <ul> list from a python list."""
    stri = '<ul>'
    for k in list:
        if hasattr(k, 'keys'):
            stri += '<li>%s</li>' % (dictToString(k))
        elif hasattr(k, 'append'):
            stri += '<li>%s</li>' % (listToString(k))
        else:
            stri += '<li>%s </li>' % (k)
    stri += '</ul>'
    return stri


@register.filter
def print_keys(dictionary):
    stri = '<ul>'

    for k in dictionary.keys():
        if k == 'DrHookProfile':
            popov = ''
            if isinstance(dictionary.get(k), dict):
                for u in dictionary.get(k).keys():
                    popov += '  %s %s ' % (u, dictionary.get(k).get(u))
                stri += (
                    "<li><button class='btn btn-default btn-primary' data-html='true' data-toggle='popover' title='%s' data-content='%s'>%s</button></li>"
                    % ('toto', popov, k)
                )
            else:
                for u in list(dictionary.get(k)):
                    if isinstance(u, dict):
                        for a in u.keys():
                            if isinstance(u.get(a), dict):
                                for b in u[a].keys():
                                    popov += '%s %s <br /> ' % (b, u.get(a).get(b))
                            else:
                                popov += '%s %s <br /> ' % (a, u.get(a))

                    else:
                        popov += '%s <br /> ' % (u)

                stri += (
                    "<li><button class='btn btn-default btn-primary' data-html='true' data-toggle='popover' title='%s' data-content='%s'>%s</button></li>"
                    % (k, popov, k)
                )
        elif k == 'Norms at each step':
            stri += '<li>%s : %s </li>' % (k, 'TODO')
        else:
            stri += '<li>%s : %s </li>' % (k, dictionary.get(k))
    stri += '</ul>'
    return stri


@register.filter
def print_details(dictionary):
    popov = ''
    popovTitle = ''
    for k in dictionary.keys():
        if k == 'head_headkeys':
            continue
        elif k == 'Reference is':
            popovTitle = 'Ref:'
            for u in dictionary.get(k).keys():
                popovTitle += '  %s %s <br /> ' % (u, dictionary.get(k).get(u))
            continue
        substr = ''
        if isinstance(dictionary.get(k), dict):
            for u in dictionary.get(k).keys() - 'head_headkeys':
                substr += '  %s %s <br /> ' % (u, dictionary.get(k).get(u))
        elif type(dictionary.get(k)) in [str, float, bool]:
            substr += str(dictionary.get(k))
        else:
            substr += 'TOTO %s' % (k)
        popov += '%s : %s <br />' % (k, substr)
    stri = (
        "<button class='btn btn-default btn-primary float-right' data-html='true' data-toggle='popover' title='%s' data-content='%s'>+</button>"
        % (popovTitle, popov)
    )

    return stri
