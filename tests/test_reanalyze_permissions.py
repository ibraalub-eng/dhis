"""Verify that /analysis/reanalyze-all requires analysis.run.

Matching /dashboard/recalculate-completeness which also requires dashboard.write.
Viewer role (without analysis.run) must get 403.
Admin role and superadmin (both have analysis.run) must get 200.
"""
import pytest
from unittest.mock import patch
from app.database import get_db
from app.core.deps import get_current_user
from app.core.security import hash_password
from app.models import User, Role, Permission, Hospital
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _clear_bypass(app, _bypass_auth):
    """Remove conftest's FakeSuperAdmin so real JWT auth is tested."""
    app.dependency_overrides.pop(get_current_user, None)
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture
def client(app, db_session):
    sess = db_session

    def override_get_db():
        try:
            yield sess
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Seed permissions
    for code in ['analysis.read', 'analysis.run', 'hospitals.unrestricted', 'settings.read']:
        if not sess.query(Permission).filter_by(codename=code).first():
            sess.add(Permission(codename=code))
            sess.flush()

    read_perm = sess.query(Permission).filter_by(codename='analysis.read').first()
    run_perm = sess.query(Permission).filter_by(codename='analysis.run').first()
    unrestricted_perm = sess.query(Permission).filter_by(codename='hospitals.unrestricted').first()

    # Viewer role: analysis.read only
    viewer_role = Role(name='test_viewer')
    viewer_role.permissions.append(read_perm)
    sess.add(viewer_role)
    sess.flush()

    # Admin role: analysis.read + dashboard.write
    admin_role = Role(name='test_admin')
    admin_role.permissions.extend([read_perm, run_perm, unrestricted_perm])
    sess.add(admin_role)
    sess.flush()

    # Analyst role: may run analysis, but has no unrestricted hospital access.
    analyst_role = Role(name='test_analyst')
    analyst_role.permissions.extend([read_perm, run_perm])
    sess.add(analyst_role)
    sess.flush()

    # Users
    viewer = User(username='viewer', email='viewer@test.com', full_name='Viewer',
                  password_hash=hash_password('test123'), roles=[viewer_role])
    admin = User(username='admin_user', email='admin@test.com', full_name='Admin',
                 password_hash=hash_password('test123'), roles=[admin_role])
    superadmin = User(username='superadmin', email='sa@test.com', full_name='SA',
                      password_hash=hash_password('test123'), is_superuser=True)

    assigned_hospital = sess.query(Hospital).order_by(Hospital.id).first()
    analyst = User(
        username='analyst', email='analyst@test.com', full_name='Analyst',
        password_hash=hash_password('test123'),
        roles=[analyst_role],
        hospitals=[assigned_hospital],
    )
    analyst_without_hospitals = User(
        username='analyst_empty', email='analyst-empty@test.com',
        full_name='Analyst Without Hospitals',
        password_hash=hash_password('test123'),
        roles=[analyst_role],
    )

    sess.add_all([viewer, admin, superadmin, analyst, analyst_without_hospitals])
    sess.commit()

    c = TestClient(app, raise_server_exceptions=False)
    yield c
    app.dependency_overrides.clear()


def _login(client, username, password='test123'):
    r = client.post('/auth/login', json={'username': username, 'password': password})
    assert r.status_code == 200, f'Login {username} failed: {r.status_code}'
    return r.json()['access_token']


def _post_reanalyze(client, token):
    return client.post(
        '/analysis/reanalyze-all',
        params={'force': 'true'},
        headers={'Authorization': f'Bearer {token}'},
    )


class TestReanalyzePermissions:
    def test_viewer_gets_403(self, client):
        token = _login(client, 'viewer')
        resp = _post_reanalyze(client, token)
        assert resp.status_code == 403

    def test_admin_with_analysis_run_gets_200(self, client):
        token = _login(client, 'admin_user')
        with patch('app.api.analysis._run_reanalyze_all', return_value={'analyzed': 0, 'skipped': 0}):
            resp = _post_reanalyze(client, token)
        assert resp.status_code == 200
        data = resp.json()
        assert 'task_id' in data

    def test_superadmin_gets_200(self, client):
        token = _login(client, 'superadmin')
        with patch('app.api.analysis._run_reanalyze_all', return_value={'analyzed': 0, 'skipped': 0}):
            resp = _post_reanalyze(client, token)
        assert resp.status_code == 200
        data = resp.json()
        assert 'task_id' in data

    def test_analyst_only_processes_assigned_hospital(self, client):
        token = _login(client, 'analyst')
        with patch(
            'app.api.analysis._run_reanalyze_all',
            return_value={'analyzed': 0, 'skipped': 0},
        ) as mocked:
            resp = _post_reanalyze(client, token)

        assert resp.status_code == 200
        assert 'task_id' in resp.json()
        assert mocked.called
        hospitals_arg = mocked.call_args.args[0]
        assert len(hospitals_arg) == 1
        assert hospitals_arg[0].name == 'General Hospital'

    def test_analyst_without_hospitals_gets_403(self, client):
        token = _login(client, 'analyst_empty')
        resp = _post_reanalyze(client, token)
        assert resp.status_code == 403
