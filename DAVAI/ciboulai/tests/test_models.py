import json

import pytest

from ciboulai.models import TaskInstance, getOrValue, symbolToCode
from ciboulai.tests.factories import comparison, make_exp, make_task, make_ti, payload


@pytest.mark.django_db
class TestGetOrValue:
    def test_nested_access(self):
        dico = {'a': {'b': {'c': 42}}}
        assert getOrValue(dico, ['a', 'b', 'c'], 'default') == 42

    def test_missing_key_returns_default(self):
        dico = {'a': {'b': {}}}
        assert getOrValue(dico, ['a', 'b', 'c'], 'default') == 'default'

    def test_missing_top_level_key(self):
        assert getOrValue({}, ['a'], None) is None


class TestSymbolToCode:
    def test_mapping(self):
        assert symbolToCode['OK'] == 'ok'
        assert symbolToCode['KO'] == 'ko'
        assert symbolToCode['F'] == 'ko'
        assert symbolToCode['?'] == 'tc'
        assert symbolToCode['!'] == 'se'
        assert symbolToCode['IF'] == 'se'
        assert symbolToCode['+'] == 'tc'
        assert symbolToCode['X'] == 'cr'
        assert symbolToCode['X=R'] == 'cr'
        assert symbolToCode['X:R?'] == 'cr'
        assert symbolToCode['0'] == 'nc'
        assert symbolToCode['-'] == 'nc'
        assert symbolToCode['E!'] == 'tc'


@pytest.mark.django_db
class TestUpdateSymbol:
    @pytest.mark.parametrize(
        'status,expected',
        [
            ('OK', 'ok'),
            ('KO', 'ko'),
            ('F', 'ko'),
            ('?', 'tc'),
            ('!', 'se'),
            ('IF', 'se'),
            ('+', 'tc'),
            ('X', 'cr'),
            ('X=R', 'cr'),
            ('X:R?', 'cr'),
            ('0', 'nc'),
            ('-', 'nc'),
            ('E!', 'tc'),
        ],
    )
    def test_direct_status(self, status, expected):
        exp = make_exp()
        ti = make_ti(exp, doc=payload(itself_symbol=status))
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == expected

    def test_e_with_continuity_none(self):
        exp = make_exp()
        ti = make_ti(exp, doc={'itself': {'Status': {'symbol': 'E'}}})
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == 'tc'

    def test_e_with_consistency_none(self):
        exp = make_exp()
        ti = make_ti(exp, doc={'itself': {'Status': {'symbol': 'E'}}, 'continuity': comparison('OK')})
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == 'tc'

    def test_e_with_continuity_without_comparison_status(self):
        exp = make_exp()
        ti = make_ti(
            exp,
            doc={
                'itself': {'Status': {'symbol': 'E'}},
                'continuity': {},
                'consistency': comparison('OK'),
            },
        )
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == 'tc'

    @pytest.mark.parametrize(
        'continuity,consistency,expected',
        [
            ('KO', 'OK', 'ko'),
            ('OK', 'KO', 'ko'),
            ('?', 'OK', 'tc'),
            ('!', 'OK', 'se'),
            ('OK', 'OK', 'ok'),
            ('foo', 'bar', 'nc'),
            ('OK', None, 'ok'),
        ],
    )
    def test_e_comparison_matrix(self, continuity, consistency, expected):
        exp = make_exp()
        doc = {
            'itself': {'Status': {'symbol': 'E'}},
            'continuity': comparison(continuity),
        }
        if consistency is not None:
            doc['consistency'] = comparison(consistency)
        else:
            doc['consistency'] = {}
        ti = make_ti(exp, doc=doc)
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == expected

    def test_missing_itself_keeps_pd(self):
        exp = make_exp()
        ti = make_ti(exp, doc={'continuity': comparison('OK')})
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == 'pd'

    def test_unknown_status_keeps_pd(self):
        exp = make_exp()
        ti = make_ti(exp, doc=payload(itself_symbol='Z'))
        ti.updateSymbol()
        ti.refresh_from_db()
        assert ti.symbol == 'pd'


@pytest.mark.django_db
class TestCiboulexp:
    def test_str(self):
        assert str(make_exp(xpid='dv-01@u')) == 'dv-01@u'

    def test_json_summary_counts_by_symbol(self):
        exp = make_exp()
        make_ti(exp, task=make_task('t_ok'), doc=payload(itself_symbol='OK'), symbol='ok')
        make_ti(exp, task=make_task('t_ko'), doc=payload(itself_symbol='KO'), symbol='ko')
        make_ti(exp, task=make_task('t_cr'), doc=payload(itself_symbol='X'), symbol='cr')
        make_ti(exp, task=make_task('t_nc'), doc=payload(itself_symbol='0'), symbol='nc')
        summary = exp.jsonSummary
        assert summary['sum'] == 4
        assert summary['ok'] == 1
        assert summary['ko'] == 1
        assert summary['cr'] == 1
        assert summary['nc'] == 1
        assert summary['tc'] == 0

    def test_json_summary_empty_experiment(self):
        assert make_exp().jsonSummary == {
            'sum': 0,
            'ok': 0,
            'ko': 0,
            'cr': 0,
            'tc': 0,
            'se': 0,
            'nc': 0,
            'pd': 0,
        }

    @pytest.mark.parametrize(
        'symbol,css',
        [
            ('ok', 'table-success'),
            ('ko', 'table-danger'),
            ('cr', 'table-warning'),
            ('tc', 'table-warning'),
            ('se', 'table-warning'),
        ],
    )
    def test_symbol_summary_css_class(self, symbol, css):
        exp = make_exp()
        make_ti(exp, task=make_task('t_main'), doc=payload(), symbol=symbol)
        make_ti(exp, task=make_task('t_other'), doc=payload(), symbol='pd')
        assert f"class='align-middle {css}'" in exp.symbolSummary(symbol)

    def test_symbol_summary_zero_count_has_no_class(self):
        exp = make_exp()
        make_ti(exp, doc=payload(), symbol='ok')
        cell = exp.symbolSummary('ko')
        assert 'table-danger' not in cell
        assert '0 <small>(0.0%)</small>' in cell

    def test_symbol_summary_single_instance(self):
        exp = make_exp()
        make_ti(exp, doc=payload(), symbol='ok')
        assert '(0.0%)' in exp.symbolSummary('ko')

    def test_symbol_summary_properties(self):
        exp = make_exp()
        make_ti(exp, task=make_task('t_ko'), doc=payload(itself_symbol='KO'), symbol='ko')
        make_ti(exp, task=make_task('t_ok'), doc=payload(itself_symbol='OK'), symbol='ok')
        assert 'table-danger' in exp.symbolSummary_ko
        assert 'table-success' in exp.symbolSummary_ok

    def test_reference_link(self):
        ref = make_exp(xpid='dv-ref@user')
        exp = make_exp(xpid='dv-02@u', reference=ref)
        assert exp.reference.xpid == 'dv-ref@user'


@pytest.mark.django_db
class TestTaskInstance:
    def test_str(self):
        exp = make_exp(xpid='dv-01@u')
        ti = make_ti(exp, task=make_task('mytask'))
        assert str(ti) == 'mytask : dv-01@u'

    def test_unique_together(self):
        from django.db import IntegrityError

        exp = make_exp()
        task = make_task('mytask')
        make_ti(exp, task=task)
        with pytest.raises(IntegrityError):
            TaskInstance.objects.create(expRef=exp, taskRef=task, jsonTask=json.dumps(payload()), symbol='pd')
