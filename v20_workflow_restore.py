"""Resolve a prior durable artifact without silently falling back to stale state."""
import json, os, subprocess
from v20_security import validate_repository


def choose_artifact(pages):
    artifacts = [a for page in pages for a in page['artifacts'] if a['name'] == 'v20-durable-state']
    if not artifacts:
        raise ValueError('No durable artifact; explicitly bootstrap first')
    latest = max(artifacts, key=lambda a: (a['created_at'], int(a['id'])))
    if latest['expired']:
        raise ValueError('Latest durable artifact expired; restore a verified backup')
    run = str(latest['workflow_run']['id'])
    if not run.isdecimal(): raise ValueError('Invalid run ID')
    return run


def resolve(env, fetch):
    validate_repository(env)
    prior, restore = env.get('PRIOR',''), env.get('RESTORE') == 'true'
    if env.get('AUTO') == 'true':
        if prior or restore or env.get('CURRENT') != 'true':
            raise ValueError('Automatic restore requires current execution and no manual restore inputs')
        prior = choose_artifact(fetch())
        restore = True
    if prior and not prior.isdecimal(): raise ValueError('Invalid prior run ID')
    return prior, restore


def main():
    def fetch():
        return json.loads(subprocess.check_output(['gh','api','--paginate','--slurp',f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts?name=v20-durable-state&per_page=100"],text=True))
    run, restore = resolve(os.environ, fetch)
    with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf-8') as out:
        out.write(f'run_id={run}\nrestore={str(restore).lower()}\n')

if __name__ == '__main__': main()
