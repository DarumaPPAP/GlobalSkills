"""グローバル台帳・Scope・Revisionと導入の回帰テスト。"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rule_context import build_context
from rule_context_index import INDEX_NAME, HOOK_NAME, install, load_session, read_json, write_json


class RuleContextIndexTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.remote = self.root / 'remote'
        self.remote.mkdir()
        self.git(self.remote, 'init', '-q', '-b', 'main')
        self.git(self.remote, 'config', 'user.name', 'Test')
        self.git(self.remote, 'config', 'user.email', 'test@example.invalid')
        self.docs = ['development/README.md', 'development/design.md',
                     'development/decision.md', 'development/review.md']
        (self.remote / 'development').mkdir()
        (self.remote / 'AGENTS.md').write_text('入口', encoding='utf-8')
        (self.remote / self.docs[0]).write_text(
            '[設計原則](design.md)\n[Architecture判断](decision.md)\n'
            '[共通レビューChecklist](review.md)\n[設計原則](design.md)\n', encoding='utf-8')
        for path in self.docs[1:]:
            (self.remote / path).write_text('本文・条件・例外\n' * 1000, encoding='utf-8')
        self.git(self.remote, 'add', '.')
        self.git(self.remote, 'commit', '-qm', 'baseline')
        self.revision = self.git(self.remote, 'rev-parse', 'HEAD').decode().strip()
        self.repo = self.root / 'local KB'
        subprocess.check_output(['git', 'clone', '-q', str(self.remote), str(self.repo)])
        self.index = read_json(Path(__file__).with_name(INDEX_NAME))
        source = self.index['sources']['UnityKB']
        source.update(local_repo=str(self.repo), remote=str(self.remote), experiment_revision=self.revision)
        self.projects = []
        for name in ['ゲーム A', 'Game B']:
            project = self.root / name
            for path in ['Assets', 'Packages', 'ProjectSettings']:
                (project / path).mkdir(parents=True)
            (project / 'Packages/manifest.json').write_text('{}')
            (project / 'ProjectSettings/ProjectVersion.txt').write_text('m_EditorVersion: 6000.3.2f1')
            self.projects.append(project)

    def git(self, repo, *args):
        return subprocess.check_output(['git', '-C', str(repo), *args])

    def test_two_projects_share_one_index_and_original_experiment_payload(self):
        expected = build_context(str(self.repo), self.revision, self.docs)
        for project in self.projects:
            self.assertEqual(load_session(self.index, project / 'Assets', 'experiment'), expected)
            self.assertFalse((project / '.codex').exists())

    def test_non_unity_skips_before_accessing_sources(self):
        self.assertIsNone(load_session({}, self.root, 'normal'))
        self.assertIsNone(load_session({}, self.root, 'experiment'))
        result = subprocess.run([sys.executable, str(Path(__file__).with_name('rule_context_index.py')),
                                 '--index', str(self.root / 'missing.json'), '--hook'],
                                input=json.dumps({'cwd': str(self.root)}).encode(), capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('additionalContext', json.loads(result.stdout)['hookSpecificOutput'])

    def test_normal_uses_latest_remote_without_changing_checkout_and_follows_index(self):
        old_head = self.git(self.repo, 'rev-parse', 'HEAD')
        (self.remote / 'development/design.md').rename(self.remote / 'development/new.md')
        index_path = self.remote / self.docs[0]
        index_path.write_text(index_path.read_text(encoding='utf-8').replace('design.md', 'new.md'), encoding='utf-8')
        self.git(self.remote, 'add', '-A')
        self.git(self.remote, 'commit', '-qm', 'new index')
        latest = self.git(self.remote, 'rev-parse', 'HEAD').decode().strip()
        actual = load_session(self.index, self.projects[0], 'normal')
        paths = ['AGENTS.md', self.docs[0], 'development/new.md', *self.docs[2:]]
        self.assertEqual(actual, build_context(str(self.repo), latest, paths))
        self.assertEqual(self.git(self.repo, 'rev-parse', 'HEAD'), old_head)
        self.assertEqual(self.git(self.repo, 'status', '--porcelain'), b'')
        self.assertEqual(load_session(self.index, self.projects[0], 'experiment'),
                         build_context(str(self.repo), self.revision, self.docs))

    def test_missing_or_ambiguous_index_link_fails(self):
        source = self.index['sources']['UnityKB']
        source['session_links'] = ['不存在']
        with self.assertRaises(ValueError):
            load_session(self.index, self.projects[0], 'experiment')
        source['session_links'] = ['設計原則']
        index_path = self.remote / self.docs[0]
        with index_path.open('a', encoding='utf-8') as f:
            f.write('[設計原則](other.md)\n')
        self.git(self.remote, 'add', '.')
        self.git(self.remote, 'commit', '-qm', 'ambiguous')
        with self.assertRaises(ValueError):
            load_session(self.index, self.projects[0], 'normal')

    def test_install_preserves_other_hooks_and_local_index(self):
        home = self.root / 'Codex Home'
        home.mkdir()
        unrelated = {'matcher': 'startup', 'hooks': [{'type': 'command', 'command': 'echo other'}]}
        original = {'hooks': {'SessionStart': [unrelated], 'Stop': [unrelated]}}
        write_json(home / 'hooks.json', original)
        write_json(home / INDEX_NAME, self.index)
        (home / 'AGENTS.md').write_text('既存指示', encoding='utf-8')
        install(home, 'experiment', None)
        install(home, 'experiment', None)
        cfg = read_json(home / 'hooks.json')
        self.assertEqual(cfg['hooks']['Stop'], original['hooks']['Stop'])
        self.assertEqual(cfg['hooks']['SessionStart'][0], unrelated)
        self.assertEqual(len(cfg['hooks']['SessionStart']), 2)
        hook = cfg['hooks']['SessionStart'][1]['hooks'][0]
        self.assertEqual(hook['statusMessage'], HOOK_NAME)
        self.assertEqual(hook['additionalContextLimit'], 0)
        self.assertEqual(hook['onFailure'], 'block')
        self.assertEqual(read_json(home / 'hooks.json.rule-context.bak'), original)
        self.assertEqual(read_json(home / INDEX_NAME), self.index)
        self.assertEqual((home / 'AGENTS.md').read_text(encoding='utf-8'), '既存指示')
        for project in self.projects:
            run = subprocess.run([sys.executable, str(home / 'scripts/rule_context_index.py'),
                                  '--index', str(home / INDEX_NAME), '--mode', 'experiment', '--hook'],
                                 input=json.dumps({'cwd': str(project)}, ensure_ascii=False).encode('utf-8'),
                                 cwd=self.root, capture_output=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            payload = json.loads(run.stdout)['hookSpecificOutput']
            self.assertEqual(payload['hookEventName'], 'SessionStart')
            self.assertEqual(payload['additionalContext'], build_context(str(self.repo), self.revision, self.docs))
        install(home, 'normal', None)
        self.assertEqual(len(read_json(home / 'hooks.json')['hooks']['SessionStart']), 2)
        self.assertIn('--mode normal', read_json(home / 'hooks.json')['hooks']['SessionStart'][1]['hooks'][0]['command'])


if __name__ == '__main__':
    unittest.main()
