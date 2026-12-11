import json

import pytest
from django.contrib.auth import get_user_model

from ciboulai.models import Ciboulexp, Note, Task, TaskInstance
from ciboulai.tests.factories import comparison, make_exp, make_note, make_task, make_ti, payload


@pytest.mark.django_db
class TestFront:
    def test_empty_database(self, client):
        response = client.get('/')
        assert response.status_code == 200
        assert b'Davai recent tests' in response.content

    def test_lists_experiments(self, client):
        for i in range(12):
            make_exp(xpid=f'dv-{i:04d}@u')
        response = client.get('/')
        assert response.status_code == 200
        assert b'Davai recent tests' in response.content
        assert b'dv-0011@u' in response.content

    def test_all_parameter(self, client):
        make_exp(xpid='dv-old@u')
        for i in range(120):
            make_exp(xpid=f'dv-{i:04d}@u')
        response = client.get('/?all=1')
        assert response.status_code == 200
        assert b'Davai all tests' in response.content

    def test_pagination(self, client):
        for i in range(25):
            make_exp(xpid=f'dv-{i:04d}@u')
        response = client.get('/?page=3')
        assert response.status_code == 200
        assert b'dv-0004@u' in response.content

    def test_page_beyond_last_shows_last_page(self, client):
        for i in range(25):
            make_exp(xpid=f'dv-{i:04d}@u')
        response = client.get('/?page=99')
        assert response.status_code == 200
        assert response.context['page'] == 3
        assert b'dv-0000@u' in response.content

    def test_page_before_first_shows_first_page(self, client):
        for i in range(25):
            make_exp(xpid=f'dv-{i:04d}@u')
        response = client.get('/?page=-5')
        assert response.context['page'] == 1
        assert b'dv-0024@u' in response.content

    def test_non_numeric_page_shows_first_page(self, client):
        make_exp(xpid='dv-01@u')
        response = client.get('/?page=abc')
        assert response.status_code == 200
        assert b'dv-01@u' in response.content

    def test_pagination_window_is_compact_and_keeps_all(self, client):
        for i in range(120):
            make_exp(xpid=f'dv-{i:04d}@u')
        response = client.get('/?all=1&page=6')
        assert response.context['pageList'] == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, '...', 12]
        assert b'href="?page=7&amp;all=1"' in response.content
        assert b'href="?page=12&amp;all=1"' in response.content


@pytest.mark.django_db
class TestTaskView:
    def test_ok(self, client):
        exp = make_exp()
        make_ti(exp, task=make_task('mytask'))
        tid = Task.objects.get(name='mytask').pk
        response = client.get(f'/taskView/{tid}')
        assert response.status_code == 200
        assert b'mytask' in response.content

    def test_404_unknown_task(self, client):
        assert client.get('/taskView/9999').status_code == 404


@pytest.mark.django_db
class TestAllTasks:
    def test_ok(self, client):
        exp = make_exp()
        make_ti(exp, task=make_task('mytask'), symbol='ok')
        response = client.get('/allTasks')
        assert response.status_code == 200
        content = response.content.decode()
        assert 'mytask' in content


@pytest.mark.django_db
class TestLastTaskInstances:
    def test_ok(self, client):
        exp = make_exp()
        make_ti(exp, task=make_task('mytask'))
        response = client.get('/lastTaskInstances')
        assert response.status_code == 200
        assert b'mytask' in response.content


@pytest.mark.django_db
class TestNotesView:
    def test_ok(self, client):
        make_note(xpid='dv-01@u', task='mytask', message='hello')
        response = client.get('/notesview/')
        assert response.status_code == 200
        assert b'hello' in response.content


@pytest.mark.django_db
class TestLightView:
    def test_ok(self, client):
        exp = make_exp(xpid='dv-01@u')
        make_ti(
            exp,
            task=make_task('mytask'),
            doc=payload(itself_symbol='E', continuity=comparison('OK'), consistency=comparison('OK')),
        )
        make_note(xpid='dv-01@u', task='mytask', message='note on task')
        response = client.get(f'/lightView/{exp.pk}')
        assert response.status_code == 200
        assert b'dv-01@u' in response.content

    def test_404_unknown_exp(self, client):
        assert client.get('/lightView/9999').status_code == 404


@pytest.mark.django_db
class TestGetSummary:
    def test_by_xpid(self, client):
        exp = make_exp(xpid='dv-01@u')
        make_ti(exp, symbol='ok')
        response = client.get('/getSummary/dv-01@u')
        assert response.status_code == 200
        data = response.json()
        assert data['message'] == 'OK'
        assert data['xpid'] == 'dv-01@u'
        assert data['summary'] == {'sum': 1, 'ok': 1, 'ko': 0, 'cr': 0, 'tc': 0, 'se': 0, 'nc': 0, 'pd': 0}

    def test_by_pk(self, client):
        exp = make_exp(xpid='dv-01@u')
        response = client.get(f'/getSummary/{exp.pk}')
        assert response.json()['xpid'] == 'dv-01@u'

    def test_unknown_returns_message(self, client):
        response = client.get('/getSummary/does-not-exist')
        assert response.status_code == 200
        assert 'do no exists' in response.json()['message']

    def test_without_reference_returns_null(self, client):
        exp = make_exp(xpid='dv-01@u')
        response = client.get(f'/getSummary/{exp.pk}')
        assert response.json()['reference'] is None


@pytest.mark.django_db
class TestUpdateSymbols:
    def test_recomputes_symbols(self, client):
        exp = make_exp(xpid='dv-01@u')
        ti = make_ti(exp, doc=payload(itself_symbol='KO'), symbol='pd')
        response = client.get(f'/updateSymbols/{exp.pk}')
        assert response.status_code == 200
        assert response.json() == {'message': 'done'}
        ti.refresh_from_db()
        assert ti.symbol == 'ko'


@pytest.mark.django_db
class TestAddNote:
    def test_creates_note(self, client):
        response = client.get('/addNote/?xpid=dv-01@u&task=mytask&message=hello')
        assert response.status_code == 200
        assert 'correctement' in response.json()['message']
        assert Note.objects.filter(xpid='dv-01@u', task='mytask', message='hello').exists()


@pytest.mark.django_db
class TestAjaxXpids:
    def test_lists_xpids_desc(self, client):
        make_exp(xpid='dv-01@u')
        make_exp(xpid='dv-02@u')
        response = client.get('/ajaxXpids/')
        assert response.status_code == 200
        xpids = [item['xpid'] for item in response.json()]
        assert xpids == ['dv-02@u', 'dv-01@u']


@pytest.mark.django_db
class TestAjaxLoadModal:
    def test_loads_task_modal(self, client):
        exp = make_exp(xpid='dv-01@u')
        make_ti(
            exp,
            task=make_task('mytask'),
            doc={
                'itself': {'Status': {'symbol': 'OK'}},
                'continuity': {'comparisonStatus': {'symbol': 'OK'}},
                'consistency': {'comparisonStatus': {'symbol': 'OK'}},
            },
        )
        response = client.get('/ajaxLoadModal/?ciboulexpId=%d&modalId=1' % exp.pk)
        assert response.status_code == 200
        data = response.json()
        assert data['message'] == 'OK'
        assert set(data['reponse'].keys()) == {'itself', 'continuity', 'consistency'}

    def test_unknown_exp_returns_error_json(self, client):
        response = client.get('/ajaxLoadModal/?ciboulexpId=9999&modalId=1')
        assert response.status_code == 200
        data = response.json()
        assert data['error'] != ''
        assert data['reponse'] == {}


@pytest.mark.django_db
class TestApi:
    def test_get_refused(self, client):
        response = client.get('/api/')
        data = response.json()
        assert data['returnCode'] == -1

    def test_post_wrong_token(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        response = client.post(
            '/api/', {'xpid': 'dv-01@u', 'jsonData': '{}', 'type': 'xpinfo', 'token': 'wrong'}
        )
        data = response.json()
        assert data['returnCode'] == 1
        assert 'Token' in data['message']

    def test_xpinfo_creates_experiment(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        xpinfo = {'xpid': 'dv-01@u', 'user': 'someuser'}
        response = client.post(
            '/api/',
            {
                'xpid': 'dv-01@u',
                'jsonData': json.dumps({'xpinfo': xpinfo}),
                'type': 'xpinfo',
                'token': 'sekret',
            },
        )
        data = response.json()
        assert data['returnCode'] == 0
        exp = Ciboulexp.objects.get(xpid='dv-01@u')
        assert exp.user == 'someuser'
        assert json.loads(exp.xpinfo)['xpid'] == 'dv-01@u'

    def test_xpinfo_without_xpinfo_key(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        response = client.post(
            '/api/',
            {'xpid': 'dv-01@u', 'jsonData': json.dumps({'nope': 1}), 'type': 'xpinfo', 'token': 'sekret'},
        )
        assert response.json()['returnCode'] == 1

    def test_xpinfo_resets_existing_experiment(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        exp = make_exp(xpid='dv-01@u', user='olduser')
        make_ti(exp)
        xpinfo = {'xpid': 'dv-01@u', 'user': 'newuser'}
        response = client.post(
            '/api/',
            {
                'xpid': 'dv-01@u',
                'jsonData': json.dumps({'xpinfo': xpinfo}),
                'type': 'xpinfo',
                'token': 'sekret',
            },
        )
        assert response.json()['returnCode'] == 0
        exp.refresh_from_db()
        assert exp.user == 'newuser'
        assert TaskInstance.objects.filter(expRef=exp).count() == 0
        assert 'reset' in response.json()['message']

    def test_xpinfo_with_reference(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        ref = make_exp(xpid='dv-ref@u')
        xpinfo = {'xpid': 'dv-01@u', 'user': 'u', 'ref_xpid': 'dv-ref@u'}
        client.post(
            '/api/',
            {
                'xpid': 'dv-01@u',
                'jsonData': json.dumps({'xpinfo': xpinfo}),
                'type': 'xpinfo',
                'token': 'sekret',
            },
        )
        exp = Ciboulexp.objects.get(xpid='dv-01@u')
        assert exp.reference == ref

    def test_taskinfo_unknown_xpid(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        response = client.post(
            '/api/',
            {
                'xpid': 'dv-nobody@u',
                'jsonData': json.dumps({'mytask': {}}),
                'type': 'task',
                'token': 'sekret',
            },
        )
        data = response.json()
        assert data['returnCode'] == 1
        assert 'need to call xpinfo' in data['message']

    def test_taskinfo_creates_task_and_instance(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        make_exp(xpid='dv-01@u')
        taskdoc = {'mytask': {'itself': {'Status': {'symbol': 'KO'}}}}
        response = client.post(
            '/api/',
            {'xpid': 'dv-01@u', 'jsonData': json.dumps(taskdoc), 'type': 'task', 'token': 'sekret'},
        )
        assert response.json()['returnCode'] == 0
        task = Task.objects.get(name='mytask')
        ti = TaskInstance.objects.get(expRef__xpid='dv-01@u', taskRef=task)
        # symbol is recomputed on ingest
        assert ti.symbol == 'ko'

    def test_taskinfo_updates_existing_instance(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        exp = make_exp(xpid='dv-01@u')
        task = make_task('mytask')
        make_ti(exp, task=task, doc={'itself': {'Status': {'symbol': 'OK'}}, 'extra': 'v1'})
        # partial update without 'itself' merges into the stored dict
        response = client.post(
            '/api/',
            {
                'xpid': 'dv-01@u',
                'jsonData': json.dumps({'mytask': {'extra': 'v2'}}),
                'type': 'task',
                'token': 'sekret',
            },
        )
        assert response.json()['returnCode'] == 0
        ti = TaskInstance.objects.get(expRef=exp, taskRef=task)
        stored = json.loads(ti.jsonTask)
        assert stored['extra'] == 'v2'
        assert stored['itself']['Status']['symbol'] == 'OK'

    def test_bad_type(self, client, monkeypatch):
        monkeypatch.setenv('DAVAI_POST_PWD', 'sekret')
        response = client.post(
            '/api/',
            {'xpid': 'dv-01@u', 'jsonData': '{}', 'type': 'nonsense', 'token': 'sekret'},
        )
        assert response.json()['returnCode'] == -2


@pytest.mark.django_db
class TestAdminApi:
    def make_users(self):
        User = get_user_model()
        User.objects.create_superuser('boss', 'b@c.l', 'boss-pw')
        User.objects.create_user('staff', 's@c.l', 'staff-pw', is_staff=True)
        User.objects.create_user('plain', 'p@c.l', 'plain-pw')

    def admin_post(self, client, url, user='boss', password='boss-pw', **extra):
        return client.post(url, {'user': user, 'password': password, **extra})

    def test_filter_post_only(self, client):
        assert client.get('/api/admin/filter/').status_code == 405

    def test_filter_requires_staff(self, client):
        self.make_users()
        response = self.admin_post(
            client, '/api/admin/filter/', user='plain', password='plain-pw', object='ciboulexp', query='{}'
        )
        assert response.status_code == 403

    def test_filter_bad_credentials(self, client):
        self.make_users()
        response = self.admin_post(
            client, '/api/admin/filter/', password='wrong', object='ciboulexp', query='{}'
        )
        assert response.status_code == 403

    def test_filter_returns_matching_pks(self, client):
        self.make_users()
        keep = make_exp(xpid='dv-keep@u', user='boss')
        make_exp(xpid='dv-other@u', user='someone')
        response = self.admin_post(
            client, '/api/admin/filter/', object='ciboulexp', query=json.dumps({'user': 'boss'})
        )
        assert response.status_code == 200
        data = response.json()
        assert data['message'] == 'OK'
        assert data['pks'] == [keep.pk]

    def test_filter_unknown_object(self, client):
        self.make_users()
        response = self.admin_post(client, '/api/admin/filter/', object='task', query='{}')
        assert response.status_code == 400
        assert 'unknown object' in response.json()['error']

    def test_filter_invalid_lookup(self, client):
        self.make_users()
        response = self.admin_post(
            client, '/api/admin/filter/', object='ciboulexp', query=json.dumps({'nosuchfield': 1})
        )
        assert response.status_code == 400

    def test_filter_non_json_query(self, client):
        self.make_users()
        response = self.admin_post(client, '/api/admin/filter/', object='ciboulexp', query='not json')
        assert response.status_code == 400

    def test_filter_void_returns_experiments_without_tasks(self, client):
        self.make_users()
        empty = make_exp(xpid='dv-empty@u')
        full = make_exp(xpid='dv-full@u')
        make_ti(full, task=make_task('t1'))
        response = self.admin_post(client, '/api/admin/filter/', object='ciboulexp', query='{}', void='1')
        assert response.status_code == 200
        assert response.json()['pks'] == [empty.pk]

    def test_filter_void_combines_with_query(self, client):
        self.make_users()
        empty_mine = make_exp(xpid='dv-empty-mine@u', user='me')
        make_exp(xpid='dv-empty-other@u', user='someone')
        full = make_exp(xpid='dv-full@u', user='me')
        make_ti(full, task=make_task('t1'))
        response = self.admin_post(
            client,
            '/api/admin/filter/',
            object='ciboulexp',
            query=json.dumps({'user': 'me'}),
            void='1',
        )
        assert response.json()['pks'] == [empty_mine.pk]

    def test_filter_void_rejected_for_other_objects(self, client):
        self.make_users()
        response = self.admin_post(client, '/api/admin/filter/', object='note', query='{}', void='1')
        assert response.status_code == 400
        assert '--void is not supported' in response.json()['error']

    def test_delete_post_only(self, client):
        assert client.get('/api/admin/delete/').status_code == 405

    def test_delete_requires_delete_permission(self, client):
        self.make_users()
        exp = make_exp(xpid='dv-01@u')
        response = self.admin_post(
            client,
            '/api/admin/delete/',
            user='staff',
            password='staff-pw',
            object='ciboulexp',
            ids=json.dumps([exp.pk]),
            confirm='yes',
        )
        assert response.status_code == 403
        assert Ciboulexp.objects.filter(pk=exp.pk).exists()

    def test_delete_without_confirm_deletes_nothing(self, client):
        self.make_users()
        exp = make_exp(xpid='dv-01@u')
        response = self.admin_post(client, '/api/admin/delete/', object='ciboulexp', ids=json.dumps([exp.pk]))
        assert response.status_code == 400
        assert Ciboulexp.objects.filter(pk=exp.pk).exists()

    def test_delete_bad_ids(self, client):
        self.make_users()
        for ids in ['not json', '["a string"]', '[true]']:
            response = self.admin_post(
                client, '/api/admin/delete/', object='ciboulexp', ids=ids, confirm='yes'
            )
            assert response.status_code == 400

    def test_delete_cascades_to_task_instances(self, client):
        self.make_users()
        exp = make_exp(xpid='dv-01@u')
        other = make_exp(xpid='dv-02@u')
        make_ti(exp, task=make_task('mytask'))
        make_ti(other, task=make_task('mytask'))
        response = self.admin_post(
            client, '/api/admin/delete/', object='ciboulexp', ids=json.dumps([exp.pk]), confirm='yes'
        )
        assert response.status_code == 200
        data = response.json()
        assert data['deleted'] == 2  # the experiment and its task instance
        assert not Ciboulexp.objects.filter(pk=exp.pk).exists()
        assert not TaskInstance.objects.filter(expRef=exp).exists()
        assert TaskInstance.objects.filter(expRef=other).exists()

    def test_delete_unknown_object(self, client):
        self.make_users()
        response = self.admin_post(client, '/api/admin/delete/', object='task', ids='[1]', confirm='yes')
        assert response.status_code == 400


@pytest.mark.django_db
class TestUrlPrefix:
    def test_default_prefix(self, client):
        make_exp(xpid='dv-01@u')
        response = client.get('/')
        assert b'href="/davai/"' in response.content
        assert b'href="/davai/lightView/' in response.content

    def test_custom_prefix(self, client, settings):
        settings.URL_PREFIX = '/ciboulai'
        exp = make_exp(xpid='dv-01@u')
        make_ti(exp, task=make_task('mytask'))
        response = client.get('/')
        assert b'href="/ciboulai/"' in response.content
        assert b'href="/ciboulai/lightView/' in response.content
        assert b'/davai/' not in response.content
        response = client.get(f'/lightView/{exp.pk}')
        assert b"url: '/ciboulai/addNote/'" in response.content
        assert b'/davai/' not in response.content
