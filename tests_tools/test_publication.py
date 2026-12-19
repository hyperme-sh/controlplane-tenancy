import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location('publication', Path(__file__).resolve().parents[1] / 'scripts/publish_container.py')
publication = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publication)
REVISION = 'a' * 40
IMAGE = 'sha256:' + 'b' * 64
SHA_TARGET = f'ghcr.io/hyperme-sh/controlplane-tenancy/runtime:sha-{REVISION}'
LATEST_TARGET = 'ghcr.io/hyperme-sh/controlplane-tenancy/runtime:latest'


def test_publication_plan_targets_latest_and_immutable_sha():
    plan = publication.publication_plan(REVISION, IMAGE)
    assert plan['targets'] == [SHA_TARGET, LATEST_TARGET]


@pytest.mark.parametrize('revision,image_id', [
    ('short', IMAGE),
    (REVISION, 'sha256:short'),
    ('G' * 40, IMAGE),
])
def test_invalid_revision_or_image_id_fails(revision, image_id):
    with pytest.raises(ValueError):
        publication.publication_plan(revision, image_id)


@pytest.mark.parametrize('change', [None, 'id', 'revision', 'push', 'remote'])
def test_publish_checks_identity_and_cleans_local_tag(change):
    calls = []
    def run(args, **kwargs):
        calls.append(args)
        if args[1:3] == ['image', 'inspect']:
            return SimpleNamespace(stdout=json.dumps([{'Id': IMAGE if change != 'id' and not (change == 'remote' and args[-1] != IMAGE) else 'wrong',
                'Config': {'Labels': {'org.opencontainers.image.revision': REVISION if change != 'revision' else 'wrong'}}}]))
        if args[1:3] == ['manifest', 'inspect']:
            return SimpleNamespace(returncode=1, stderr='manifest unknown', stdout='')
        if args[1] == 'push' and change == 'push':
            raise RuntimeError('push refused')
        return SimpleNamespace(returncode=0, stdout='{}')
    plan = publication.publication_plan(REVISION, IMAGE)
    if change:
        with pytest.raises((ValueError, RuntimeError)):
            publication.publish(plan, run)
    else:
        publication.publish(plan, run)
    if change in ('id', 'revision'):
        assert len(calls) == 1
    elif change is None:
        tag_calls = [args for args in calls if len(args) > 1 and args[1] == 'tag']
        assert tag_calls[0] == ['docker', 'tag', IMAGE, SHA_TARGET]
        assert calls[-1] == ['docker', 'image', 'rm', LATEST_TARGET]


@pytest.mark.parametrize('stderr', [
    'unauthorized: access denied',
    'Error response from daemon: Get "https://ghcr.io/v2/...": net/http: timeout awaiting response headers',
    '500 Internal Server Error',
])
def test_publish_aborts_on_transient_immutable_tag_lookup(stderr):
    calls = []
    def run(args, **kwargs):
        calls.append(args)
        if args[1:3] == ['image', 'inspect']:
            return SimpleNamespace(stdout=json.dumps([{'Id': IMAGE,
                'Config': {'Labels': {'org.opencontainers.image.revision': REVISION}}}]))
        if args[1:3] == ['manifest', 'inspect']:
            return SimpleNamespace(returncode=1, stderr=stderr, stdout='')
        if args[1:3] == ['image', 'rm']:
            return SimpleNamespace(returncode=0)
        raise AssertionError(f'unexpected invocation: {args}')
    plan = publication.publication_plan(REVISION, IMAGE)
    with pytest.raises(RuntimeError, match='refusing to publish'):
        publication.publish(plan, run)
    assert not any(len(args) > 1 and args[1] == 'push' for args in calls)


def test_publish_reuses_existing_immutable_sha_tag():
    calls = []
    def run(args, **kwargs):
        calls.append(args)
        if args[1:3] == ['image', 'inspect']:
            return SimpleNamespace(stdout=json.dumps([{'Id': IMAGE,
                'Config': {'Labels': {'org.opencontainers.image.revision': REVISION}}}]))
        if args[1:3] == ['manifest', 'inspect']:
            return SimpleNamespace(returncode=0)
        return SimpleNamespace(returncode=0)
    plan = publication.publication_plan(REVISION, IMAGE)
    publication.publish(plan, run)
    push_calls = [args for args in calls if len(args) > 1 and args[1] == 'push']
    assert push_calls == [['docker', 'push', LATEST_TARGET]]


def test_active_publication_is_main_only():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / '.github/workflows/ghcr-test.yml').read_text()
    triggers = workflow.split('\non:\n', 1)[1].split('\npermissions:', 1)[0]
    assert triggers == '  push:\n    branches: [main]'
    assert "github.ref == 'refs/heads/main'" in workflow
    assert '--publish' in workflow
    assert '--channel' not in workflow
    assert "|| 'ubuntu-24.04'" in workflow
    assert 'cancel-in-progress: false' in workflow
    assert workflow.index('bash scripts/check-container.sh') < workflow.index('docker login')
    assert 'upload-artifact' not in workflow


def test_stale_main_lookup_uses_scoped_authentication():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / '.github/workflows/ghcr-test.yml').read_text()
    assert 'git ls-remote' not in workflow
    assert 'https://api.github.com/repos/hyperme-sh/controlplane-tenancy/git/ref/heads/main' in workflow
    assert "'Authorization': 'Bearer ' + os.environ['GHCR_TOKEN']" in workflow
    assert 'build_opener(NoRedirects())' in workflow
    assert 'lookup_status' in workflow