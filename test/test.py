import os
import re
import json
from os.path import dirname, join
from subprocess import check_output

import pytest
import requests
from syncloudlib.integration.hosts import add_host_alias
from syncloudlib.integration.installer import local_install, wait_for_installer
from syncloudlib.http import wait_for_rest
from requests.packages.urllib3.exceptions import InsecureRequestWarning
import snapd

DIR = dirname(__file__)
TMP_DIR = '/tmp/syncloud'
DAEMONS = ['postgresql', 'redis', 'streaming', 'sidekiq', 'web', 'nginx', 'cleaner']

requests.packages.urllib3.disable_warnings(InsecureRequestWarning)


@pytest.fixture(scope="session")
def module_setup(request, data_dir, platform_data_dir, app_dir, device, artifact_dir):
    def module_teardown():
        platform_log_dir = join(artifact_dir, 'platform')
        os.mkdir(platform_log_dir)
        device.scp_from_device('{0}/log/*'.format(platform_data_dir), platform_log_dir)

        device.run_ssh('ls -la {0}'.format(data_dir), throw=False)

        device.run_ssh('top -bn 1 -w 500 -c > {0}/top.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ps auxfw > {0}/ps.log'.format(TMP_DIR), throw=False)
        device.run_ssh('systemctl status snap.mastodon.* > {0}/mastodon.status.log'.format(TMP_DIR), throw=False)
        device.run_ssh('netstat -nlp > {0}/netstat.log'.format(TMP_DIR), throw=False)
        device.run_ssh('journalctl | tail -500 > {0}/journalctl.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /snap > {0}/snap.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /snap/mastodon > {0}/snap.mastodon.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /var/snap > {0}/var.snap.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /var/snap/mastodon > {0}/var.snap.mastodon.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /var/snap/mastodon/common > {0}/var.snap.mastodon.common.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /data > {0}/data.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('ls -la /data/mastodon > {0}/data.mastodon.ls.log'.format(TMP_DIR), throw=False)
        device.run_ssh('cp /var/snap/mastodon/common/*.log {0}'.format(TMP_DIR), throw=False)

        app_log_dir = join(artifact_dir, 'app')
        device.scp_from_device('{0}/log/*.log'.format(data_dir), app_log_dir)
        device.scp_from_device('{0}/*.log'.format(TMP_DIR), app_log_dir)
        check_output('chmod -R a+r {0}'.format(artifact_dir), shell=True)

    request.addfinalizer(module_teardown)


def test_start(module_setup, device, app, domain, device_host, artifact_dir):
    add_host_alias(app, device_host, domain)
    device.run_ssh('date', retries=100, throw=True)
    snapd.settle(device)
    device.run_ssh('mkdir {0}'.format(TMP_DIR), throw=False)
    app_log_dir = join(artifact_dir, 'app')
    os.mkdir(app_log_dir)


def test_activate_device(device):
    response = device.activate_custom()
    assert response.status_code == 200, response.text


def test_install(app_archive_path, device_host, device_password):
    local_install(device_host, device_password, app_archive_path)


def test_no_restarts_after_install(device, app_domain):
    wait_for_rest(requests.session(), 'https://{0}'.format(app_domain), 200, 100)
    assert_no_restarts(device)


def test_oidc_secret_configured(device):
    found = device.run_ssh("grep -c '^OIDC_CLIENT_SECRET=..*' /var/snap/mastodon/current/config/.env.production")
    assert found.strip() == '1'


def test_oidc_only_login(device):
    env = '/var/snap/mastodon/current/config/.env.production'
    assert device.run_ssh("grep -c '^OMNIAUTH_ONLY=true' " + env).strip() == '1'
    assert device.run_ssh("grep -c '^OIDC_UID_FIELD=preferred_username' " + env).strip() == '1'
    assert device.run_ssh("grep -c '^OIDC_END_SESSION_ENDPOINT=' " + env + " || true").strip() == '0'


def test_sign_in_offers_only_syncloud_sso(app_domain):
    response = requests.get('https://{0}/auth/sign_in'.format(app_domain), verify=False)
    assert response.status_code == 200, response.text
    assert 'button-openid_connect' in response.text
    assert '/auth/auth/openid_connect' in response.text
    assert 'id="user_password"' not in response.text
    assert 'name="user[password]"' not in response.text


def test_auth_login_redirects_to_authelia(app_domain, domain):
    session = requests.session()
    page = session.get('https://{0}/auth/sign_in'.format(app_domain), verify=False)
    assert page.status_code == 200, page.text
    token = re.search(r'name="csrf-token" content="([^"]+)"', page.text).group(1)
    response = session.post('https://{0}/auth/auth/openid_connect'.format(app_domain),
                            data={'authenticity_token': token},
                            verify=False, allow_redirects=False)
    assert response.status_code in (302, 303), response.text
    assert response.headers.get('Location', '').startswith('https://auth.{0}/'.format(domain)), response.headers


def test_storage_dir(device):
    device.run_ssh('ls -la /data/mastodon')


def test_psql(device):
    device.run_ssh("snap run mastodon.psql -U mastodon -d postgres -c '\\l'")


def test_storage_change_event(device):
    device.run_ssh('snap run mastodon.storage-change > {0}/storage-change.log'.format(TMP_DIR))


def test_access_change_event(device):
    device.run_ssh('snap run mastodon.access-change > {0}/access-change.log'.format(TMP_DIR))


def test_tootclt_change_event(device):
    device.run_ssh('snap run mastodon.tootctl > {0}/tootctl.log 2>&1'.format(TMP_DIR), retries=3)


def test_ffmpeg(device):
    device.run_ssh('/snap/mastodon/current/ruby/bin/ffmpeg --help > {0}/ffmpeg.log 2>&1'.format(TMP_DIR))


def test_ffprobe(device):
    device.run_ssh('/snap/mastodon/current/ruby/bin/ffprobe --help > {0}/ffprobe.log 2>&1'.format(TMP_DIR))


def test_file(device):
    device.run_ssh('/snap/mastodon/current/ruby/bin/file --help > {0}/file.log 2>&1'.format(TMP_DIR))


def test_backup_restore(device, artifact_dir):
    app_log_dir = join(artifact_dir, 'app')
    device.run_ssh("snap run platform.cli backup create mastodon")
    response = device.run_ssh("snap run platform.cli backup list")
    open('{0}/cli.backup.list.json'.format(app_log_dir), 'w').write(response)
    print(response)
    backup = json.loads(response)[0]
    device.run_ssh('tar tvf {0}/{1}'.format(backup['path'], backup['file']))
    device.run_ssh("snap run platform.cli backup restore {0}".format(backup['file']))


def test_reinstall(app_archive_path, app_domain, device_password):
    local_install(app_domain, device_password, app_archive_path)


def test_no_restarts_after_reinstall(device, app_domain):
    wait_for_rest(requests.session(), 'https://{0}'.format(app_domain), 200, 100)
    assert_no_restarts(device)


def assert_no_restarts(device):
    for daemon in DAEMONS:
        restarts = device.run_ssh('systemctl show -p NRestarts --value snap.mastodon.{0}.service'.format(daemon))
        assert restarts.strip() == '0', daemon
