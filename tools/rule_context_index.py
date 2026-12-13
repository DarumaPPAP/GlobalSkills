"""CODEX_HOME共通の台帳とSessionStartで選択した規約を直接供給する。"""

import argparse
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import shutil
import subprocess
import sys

from rule_context import build_context, git


INDEX_NAME = 'rule-context-index.json'
HOOK_NAME = 'Rule Context (global)'


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def unity_workspace(cwd):
    return any((p / 'Assets').is_dir()
               and (p / 'ProjectSettings/ProjectVersion.txt').is_file()
               and (p / 'Packages/manifest.json').is_file()
               for p in (cwd, *cwd.parents))


def main_revision(source):
    repo = source['local_repo']
    remote = source.get('remote') or 'https://github.com/' + source['repository'] + '.git'
    ref = source.get('main_ref', 'refs/heads/main')
    result = git(repo, 'ls-remote', '--exit-code', remote, ref).decode('ascii').split()
    if len(result) != 2 or result[1] != ref or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', result[0]):
        raise ValueError('could not resolve remote main')
    revision = result[0]
    try:
        git(repo, 'cat-file', '-e', revision + '^{commit}')
    except subprocess.CalledProcessError:
        git(repo, 'fetch', '--no-tags', '--no-recurse-submodules', '--no-write-fetch-head', remote, revision)
    return revision


def resolve_links(repo, revision, index_path, labels):
    body = git(repo, 'cat-file', 'blob', f'{revision}:{index_path}').decode('utf-8')
    links = re.findall(r'\[([^\]\n]+)\]\(([^)\s]+\.md)\)', body)
    result = []
    for label in labels:
        targets = {target for name, target in links if name == label}
        if len(targets) != 1:
            raise ValueError(f'index link missing or ambiguous: {label}')
        result.append(str(PurePosixPath(index_path).parent / targets.pop()))
    return result


def load_session(index, cwd, mode):
    if not unity_workspace(cwd):
        return None
    source = index['sources']['UnityKB']
    repo = source['local_repo']
    revision = source['experiment_revision'] if mode == 'experiment' else main_revision(source)
    index_path = source['session_index']
    paths = ([index_path] if mode == 'experiment' else source['entry_points'].copy())
    paths.extend(resolve_links(repo, revision, index_path, source['session_links']))
    return build_context(repo, revision, list(dict.fromkeys(paths)))


def hook_group(home, mode):
    args = [sys.executable, str(home / 'scripts/rule_context_index.py'),
            '--index', str(home / INDEX_NAME), '--mode', mode, '--hook']
    if os.name == 'nt':
        paths = [args[1], args[3]]
        if any(c in path for path in paths for c in '%$`!"\r\n'):
            raise ValueError('unsupported shell metacharacter in CODEX_HOME')
        command = f'python "{paths[0]}" --index "{paths[1]}" --mode {mode} --hook'
    else:
        command = shlex.join(args)
    return {'matcher': 'startup', 'hooks': [{
        'type': 'command', 'command': command, 'statusMessage': HOOK_NAME,
        'additionalContextLimit': 0, 'onFailure': 'block', 'timeout': 120,
    }]}


def install(home, mode, unity_kb):
    source = Path(__file__).resolve().parent
    index_path = home / INDEX_NAME
    hooks_path = home / 'hooks.json'
    index = read_json(index_path) if index_path.exists() else read_json(source / INDEX_NAME)
    if unity_kb:
        index['sources']['UnityKB']['local_repo'] = str(Path(unity_kb).resolve())
    config = read_json(hooks_path) if hooks_path.exists() else {}
    groups = config.setdefault('hooks', {}).setdefault('SessionStart', [])
    new_group = hook_group(home, mode)
    managed = [i for i, group in enumerate(groups) if any(
        hook.get('statusMessage') == HOOK_NAME for hook in group['hooks'])]
    if len(managed) > 1 or (managed and len(groups[managed[0]]['hooks']) != 1):
        raise ValueError('existing Rule Context hook is ambiguous; inspect hooks.json')
    if managed:
        groups[managed[0]] = new_group
    else:
        groups.append(new_group)
    if not Path(index['sources']['UnityKB']['local_repo']).is_dir():
        raise ValueError('UnityKB local_repo is missing; use --unity-kb')
    scripts = home / 'scripts'
    scripts.mkdir(parents=True, exist_ok=True)
    for name in ('rule_context.py', 'rule_context_index.py'):
        src, dst = source / name, scripts / name
        if src.resolve() != dst.resolve():
            shutil.copyfile(src, dst)
    if hooks_path.exists() and read_json(hooks_path) != config:
        backup = home / 'hooks.json.rule-context.bak'
        if not backup.exists():
            shutil.copyfile(hooks_path, backup)
    write_json(index_path, index)
    write_json(hooks_path, config)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--index', type=Path)
    parser.add_argument('--mode', choices=['normal', 'experiment'], default='normal')
    parser.add_argument('--hook', action='store_true')
    parser.add_argument('--install', action='store_true')
    parser.add_argument('--codex-home', type=Path, default=Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex'))
    parser.add_argument('--unity-kb')
    parser.add_argument('--source', help='select a configured source explicitly (Markdown only)')
    parser.add_argument('--revision', help='fixed full commit SHA for explicit source')
    parser.add_argument('paths', nargs='*')
    args = parser.parse_args()
    try:
        if args.install:
            install(args.codex_home.resolve(), args.mode, args.unity_kb)
            print(f'Installed Rule Context in {args.codex_home.resolve()} ({args.mode}); review and trust the hook in Codex.')
            return 0
        index_path = args.index or args.codex_home / INDEX_NAME
        if args.source:
            index = read_json(index_path)
            if args.hook or not args.paths:
                raise ValueError('explicit source requires Markdown paths and plain output')
            source = index['sources'][args.source]
            context = build_context(source['local_repo'], args.revision or main_revision(source), args.paths)
        elif args.hook:
            event = json.loads(sys.stdin.buffer.read().decode('utf-8'))
            cwd = Path(event['cwd']).resolve()
            context = load_session(read_json(index_path), cwd, args.mode) if unity_workspace(cwd) else None
        else:
            cwd = Path.cwd()
            context = load_session(read_json(index_path), cwd, args.mode) if unity_workspace(cwd) else None
        if args.hook:
            context = json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart',
                                                          **({'additionalContext': context} if context else {})}}, ensure_ascii=False)
        if context:
            sys.stdout.buffer.write(context.encode('utf-8'))
        return 0
    except (KeyError, TypeError, ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f'Rule Context: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
