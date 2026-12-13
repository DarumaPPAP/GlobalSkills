"""選択済みのMarkdown規約を固定Gitコミットから無加工で展開する。"""

import argparse
import hashlib
import json
from pathlib import PurePosixPath
import re
import subprocess
import sys


def git(repo, *args):
    result = subprocess.run(['git', '-C', repo, *args], capture_output=True, check=True)
    return result.stdout


def build_context(repo, revision, paths):
    if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', revision):
        raise ValueError('revision must be a full lowercase commit SHA')
    if git(repo, 'rev-parse', '--verify', revision + '^{commit}').decode('ascii').strip() != revision:
        raise ValueError('revision must identify a commit')
    if not paths or len(set(paths)) != len(paths):
        raise ValueError('select one or more distinct Markdown paths')

    parts = [
        '# Rule Context\n',
        '以下は指定Revisionの規約原文。適用範囲・採用状態・優先順位は既存の指示に従う。\n',
        'この供給は規約の採用状態や権限を変更せず、設計判断・Reviewの実施を証明しない。\n',
        f'Revision: {revision}\nDocuments: {len(paths)}\n',
    ]
    for path in paths:
        relative = PurePosixPath(path)
        if (relative.is_absolute() or relative.as_posix() != path or '..' in relative.parts
                or relative.suffix != '.md' or any(c in path for c in '\\:\r\n\0')):
            raise ValueError(f'invalid Markdown path: {path!r}')
        obj = f'{revision}:{path}'
        if git(repo, 'cat-file', '-t', obj).strip() != b'blob':
            raise ValueError(f'not a Git blob: {path}')
        raw = git(repo, 'cat-file', 'blob', obj)
        if not raw.strip():
            raise ValueError(f'empty document: {path}')
        digest = hashlib.sha256(raw).hexdigest()
        parts.extend([
            f'\n--- BEGIN DOCUMENT {path} | bytes={len(raw)} | sha256={digest} ---\n',
            raw.decode('utf-8'),
            f'\n--- END DOCUMENT {path} ---\n',
        ])
    context = ''.join(parts)
    digest = hashlib.sha256(context.encode('utf-8')).hexdigest()
    return context + f'\n--- END RULE CONTEXT | sha256={digest} ---\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--hook', action='store_true', help='Codex SessionStart JSON output')
    parser.add_argument('paths', nargs='+')
    args = parser.parse_args()
    try:
        context = build_context(args.repo, args.revision, args.paths)
    except (ValueError, UnicodeError, OSError, subprocess.CalledProcessError) as error:
        print(f'Rule Context: {error}', file=sys.stderr)
        return 1
    if args.hook:
        context = json.dumps({'hookSpecificOutput': {
            'hookEventName': 'SessionStart', 'additionalContext': context,
        }}, ensure_ascii=False)
    sys.stdout.buffer.write(context.encode('utf-8'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
