"""Publish a previously qualified image; authentication is supplied only by CI."""
import argparse
import json
import re
import subprocess

REGISTRY_IMAGE = 'ghcr.io/hyperme-sh/controlplane-tenancy/runtime'
IMMUTABLE_TAG = re.compile(r'^sha-[0-9a-f]{40}$')
MANIFEST_ABSENT = re.compile(
    r'manifest unknown|no such manifest|not found',
    re.IGNORECASE,
)


def immutable_tag_absent(manifest_result):
    """Treat only explicit not-found registry responses as absence; fail closed otherwise."""
    if manifest_result.returncode == 0:
        return False
    output = f'{manifest_result.stderr or ""}\n{manifest_result.stdout or ""}'
    if MANIFEST_ABSENT.search(output):
        return True
    detail = (manifest_result.stderr or manifest_result.stdout or '').strip()
    if not detail:
        detail = f'exit status {manifest_result.returncode}'
    raise RuntimeError('Immutable tag lookup failed; refusing to publish: ' + detail)


def publication_plan(revision, image_id):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Expected full qualified source revision')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', image_id):
        raise ValueError('Expected qualified local image ID')
    tags = [f'sha-{revision}', 'latest']
    return {'image_id': image_id, 'revision': revision,
            'targets': [REGISTRY_IMAGE + ':' + tag for tag in tags]}


def inspect_local(plan, run):
    result = run(['docker', 'image', 'inspect', plan['image_id']],
                 check=True, capture_output=True, text=True)
    inspected, = json.loads(result.stdout)
    if (inspected['Id'] != plan['image_id'] or
            inspected['Config'].get('Labels', {}).get('org.opencontainers.image.revision') != plan['revision']):
        raise ValueError('Qualified image identity or revision changed')
    return inspected


def remote_matches(plan, target, run):
    run(['docker', 'pull', target], check=True)
    remote = run(['docker', 'image', 'inspect', target],
                 check=True, capture_output=True, text=True)
    published, = json.loads(remote.stdout)
    if published['Id'] != plan['image_id']:
        raise ValueError('Published tag differs from qualified image')
    return published


def publish(plan, run=subprocess.run):
    inspect_local(plan, run)
    for target in plan['targets']:
        tag = target.rsplit(':', 1)[-1]
        try:
            if IMMUTABLE_TAG.fullmatch(tag):
                present = run(['docker', 'manifest', 'inspect', target],
                              capture_output=True, text=True)
                if not immutable_tag_absent(present):
                    published = remote_matches(plan, target, run)
                    print(json.dumps({'reused': target, 'image_id': published['Id'],
                                      'registry_digests': published.get('RepoDigests', []),
                                      'revision': plan['revision']}))
                    continue
            run(['docker', 'tag', plan['image_id'], target], check=True)
            run(['docker', 'push', target], check=True)
            published = remote_matches(plan, target, run)
            print(json.dumps({'published': target, 'image_id': published['Id'],
                              'registry_digests': published.get('RepoDigests', []),
                              'revision': plan['revision']}))
        finally:
            run(['docker', 'image', 'rm', target], check=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', required=True)
    parser.add_argument('--image-id', required=True)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args()
    plan = publication_plan(args.revision, args.image_id)
    print(json.dumps(plan, indent=2))
    if args.publish:
        publish(plan)