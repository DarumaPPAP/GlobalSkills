"""固定Revisionと原文の完全性を実Gitリポジトリで検証する。"""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name('rule_context.py')


class RuleContextTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name) / 'repo with spaces'
        self.repo.mkdir()
        self.git('init', '-q')
        self.git('config', 'user.name', 'Test')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'core.autocrlf', 'false')
        self.docs = {
            'AGENTS.md': '# 規約\r\n\r\n本文と適用条件。\r\n'.encode(),
            'development/README.md': ('# 索引\n' + '規約本文。\n' * 4000 + '最後の必須条件。').encode(),
        }
        for path, body in self.docs.items():
            target = self.repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
        (self.repo / 'invalid.md').write_bytes(b'\xff')
        (self.repo / 'empty.md').write_bytes(b'')
        self.git('add', '.')
        self.git('commit', '-qm', 'initial')
        self.revision = self.git('rev-parse', 'HEAD').decode().strip()
        (self.repo / 'AGENTS.md').write_bytes(b'changed in working tree')
        self.git('add', 'AGENTS.md')
        self.git('commit', '-qm', 'new revision')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.repo), *args])

    def run_cli(self, *paths, revision=None, hook=False):
        args = [sys.executable, str(SCRIPT), '--repo', str(self.repo),
                '--revision', revision or self.revision]
        if hook:
            args.append('--hook')
        return subprocess.run(args + list(paths), input=b'{}', capture_output=True)

    def test_exact_content_and_hash_from_pinned_revision(self):
        result = self.run_cli(*self.docs)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = result.stdout
        for path, body in self.docs.items():
            begin = f'--- BEGIN DOCUMENT {path} | bytes={len(body)} | sha256={hashlib.sha256(body).hexdigest()} ---\n'.encode()
            end = f'\n--- END DOCUMENT {path} ---\n'.encode()
            self.assertIn(begin + body + end, output)
        self.assertNotIn(b'changed in working tree', output)
        prefix, footer = output.rsplit(b'\n--- END RULE CONTEXT | sha256=', 1)
        self.assertEqual(footer, hashlib.sha256(prefix).hexdigest().encode() + b' ---\n')
        self.assertEqual(output, self.run_cli(*self.docs).stdout)

    def test_hook_preserves_full_context(self):
        plain = self.run_cli(*self.docs)
        hook = self.run_cli(*self.docs, hook=True)
        self.assertEqual(hook.returncode, 0, hook.stderr)
        data = json.loads(hook.stdout)['hookSpecificOutput']
        self.assertEqual(data['hookEventName'], 'SessionStart')
        self.assertEqual(data['additionalContext'].encode('utf-8'), plain.stdout)

    def test_missing_or_invalid_input_has_no_partial_context(self):
        for paths in [('AGENTS.md', 'missing.md'), ('AGENTS.md', 'AGENTS.md'),
                      ('AGENTS.md', '../outside.md'), ('AGENTS.md', 'invalid.md'),
                      ('AGENTS.md', 'empty.md'), ('AGENTS.md', 'development')]:
            with self.subTest(paths=paths):
                result = self.run_cli(*paths, hook=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b'')
                self.assertTrue(result.stderr)

    def test_mutable_or_unavailable_revision_is_rejected(self):
        for revision in ['HEAD', self.revision[:8], '0' * 40]:
            with self.subTest(revision=revision):
                result = self.run_cli('AGENTS.md', revision=revision)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b'')


if __name__ == '__main__':
    unittest.main()
