import json
import os
import subprocess
from v20_security import validate_repository
from v20_branch_state import remote_head

def select_mode(head, artifact_pages):
    if head is not None:
        if len(head) != 40 or any(c not in '0123456789abcdef' for c in head):
            raise ValueError('Invalid state branch revision')
        return 'restore'

    if not isinstance(artifact_pages, list) or not artifact_pages:
        raise ValueError('Cannot establish prior state inventory')

    if any(a.get('name') == 'v20-durable-state'
           for page in artifact_pages
           for a in page['artifacts']):
        raise ValueError('Prior state exists; recovery required')

    return 'bootstrap'

def main():
    validate_repository(os.environ)
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise ValueError('GitHub Actions required')

    head = remote_head('origin')
    pages = [] if head else json.loads(
        subprocess.check_output([
            'gh', 'api', '--paginate', '--slurp',
            f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/artifacts?name=v20-durable-state&per_page=100"
        ], text=True)
    )

    mode = select_mode(head, pages)

    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as out:
        out.write(f'mode={mode}\nparent={head or ""}\n')

    print('Durable state mode:', mode)

if __name__ == '__main__':
    main()
