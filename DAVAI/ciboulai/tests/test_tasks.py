import pytest

from ciboulai.models import Ciboulexp, TaskInstance
from ciboulai.tasks import updateCiboulexp
from ciboulai.tests.factories import make_exp, make_ti


@pytest.mark.django_db
class TestUpdateCiboulexp:
    def test_creates_new_experiment(self):
        result = updateCiboulexp({'xpid': 'dv-01@u', 'user': 'someuser'})
        assert result['rc'] == 0
        exp = Ciboulexp.objects.get(xpid='dv-01@u')
        assert exp.user == 'someuser'

    def test_resets_existing_experiment(self):
        exp = make_exp(xpid='dv-01@u', user='olduser')
        make_ti(exp)
        result = updateCiboulexp({'xpid': 'dv-01@u', 'user': 'newuser'})
        assert result['rc'] == 0
        exp.refresh_from_db()
        assert exp.user == 'newuser'
        assert TaskInstance.objects.filter(expRef=exp).count() == 0
        assert 'reset' in result['message']

    def test_sets_reference(self):
        ref = make_exp(xpid='dv-ref@u')
        updateCiboulexp({'xpid': 'dv-01@u', 'user': 'u', 'ref_xpid': 'dv-ref@u'})
        assert Ciboulexp.objects.get(xpid='dv-01@u').reference == ref

    def test_unknown_reference_is_ignored(self):
        make_exp(xpid='dv-01@u')
        updateCiboulexp({'xpid': 'dv-01@u', 'user': 'u', 'ref_xpid': 'dv-ghost@u'})
        assert Ciboulexp.objects.get(xpid='dv-01@u').reference is None

    def test_stores_reference_path_when_reference_not_registered(self):
        updateCiboulexp(
            {'xpid': 'dv-01@u', 'user': 'u', 'ref_xpid': 'dv-ghost@u', 'ref_xpid_path': 'some/path/to/ref'}
        )
        exp = Ciboulexp.objects.get(xpid='dv-01@u')
        assert exp.reference is None
        assert exp.reference_path == 'some/path/to/ref'

    def test_stores_reference_path_without_ref_xpid(self):
        updateCiboulexp({'xpid': 'dv-01@u', 'user': 'u', 'ref_xpid_path': 'some/path/to/ref'})
        exp = Ciboulexp.objects.get(xpid='dv-01@u')
        assert exp.reference is None
        assert exp.reference_path == 'some/path/to/ref'

    def test_known_reference_clears_reference_path(self):
        ref = make_exp(xpid='dv-ref@u')
        updateCiboulexp(
            {'xpid': 'dv-01@u', 'user': 'u', 'ref_xpid': 'dv-ref@u', 'ref_xpid_path': 'some/path/to/ref'}
        )
        exp = Ciboulexp.objects.get(xpid='dv-01@u')
        assert exp.reference == ref
        assert exp.reference_path == ''

    def test_reset_recomputes_reference_path(self):
        make_exp(xpid='dv-01@u', reference_path='stale/path')
        updateCiboulexp({'xpid': 'dv-01@u', 'user': 'u'})
        assert Ciboulexp.objects.get(xpid='dv-01@u').reference_path == ''

    def test_missing_xpid_raises(self):
        with pytest.raises(KeyError):
            updateCiboulexp({'user': 'u'})
