import json
import os
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import cleanix

ROOT = Path(__file__).resolve().parents[1]
METAINFO = ROOT / 'data' / 'br.cleanix.Cleanix.metainfo.xml'
APP_ID = 'br.cleanix.Cleanix'
HOMEPAGE = 'https://github.com/viniciuswerneck/Cleanix'


class MetainfoTest(unittest.TestCase):
    def setUp(self):
        self.root = ET.parse(METAINFO).getroot()

    def test_release_matches_project_version(self):
        releases = self.root.findall('releases/release')
        self.assertTrue(releases)
        self.assertEqual(releases[0].get('version'), cleanix.version)
        self.assertEqual(releases[0].get('version'), '0.5.0')
        self.assertEqual(releases[0].get('date'), '2026-12-01')

    def test_homepage_url(self):
        urls = {node.get('type'): node.text
                for node in self.root.findall('url')}
        self.assertEqual(urls.get('homepage'), HOMEPAGE)

    def test_launchable_and_binary_match_app_id(self):
        self.assertEqual(self.root.findtext('launchable'),
                         f'{APP_ID}.desktop')
        self.assertEqual(self.root.findtext('provides/binary'), 'cleanix')

    @unittest.skipUnless(shutil.which('appstreamcli'), 'appstreamcli ausente')
    def test_metainfo_validates(self):
        result = subprocess.run(
            ['appstreamcli', 'validate', '--no-net', str(METAINFO)],
            capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class LicenseTest(unittest.TestCase):
    def test_license_matches_declared_project_license(self):
        license_file = ROOT / 'LICENSE'
        self.assertTrue(license_file.exists())
        text = license_file.read_text(encoding='utf-8')
        self.assertIn('GNU GENERAL PUBLIC LICENSE', text)
        self.assertIn('Version 3', text)
        root = ET.parse(METAINFO).getroot()
        self.assertEqual(root.findtext('project_license'),
                         'GPL-3.0-or-later')


if __name__ == '__main__':
    unittest.main()


class InstallScriptTest(unittest.TestCase):
    def test_installs_metainfo_and_substitutes_project_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, XDG_DATA_HOME=tmp)
            result = subprocess.run(
                ['bash', str(ROOT / 'install.sh')],
                capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            apps = Path(tmp) / 'applications' / f'{APP_ID}.desktop'
            metainfo = Path(tmp) / 'metainfo' / f'{APP_ID}.metainfo.xml'
            self.assertTrue(metainfo.exists())
            text = apps.read_text(encoding='utf-8')
            self.assertNotIn('@PROJECT_DIR@', text)
            self.assertIn(f'Path={ROOT}', text)

    def test_validates_metadata_when_tools_exist(self):
        script = (ROOT / 'install.sh').read_text(encoding='utf-8')
        self.assertIn('desktop-file-validate', script)
        self.assertIn('appstreamcli validate', script)


try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


class FlatpakManifestTest(unittest.TestCase):
    @unittest.skipUnless(yaml, 'PyYAML ausente')
    def test_manifest_contract(self):
        manifest = yaml.safe_load(
            (ROOT / 'flatpak' / 'br.cleanix.Cleanix.yml').read_text(
                encoding='utf-8'))
        self.assertEqual(manifest['app-id'], APP_ID)
        self.assertEqual(manifest['runtime'], 'org.gnome.Platform')
        self.assertEqual(str(manifest['runtime-version']), '50')
        self.assertEqual(manifest['command'], 'cleanix')
        self.assertNotIn('|| true', json.dumps(manifest))
        module = manifest['modules'][0]
        commands = '\n'.join(module['build-commands'])
        self.assertIn('launcher.sh', commands)
        self.assertIn('make-desktop.sh', commands)
        self.assertIn('skip', module['sources'][0])
        for skipped in ('.git', 'tests', 'docs', 'build-dir'):
            self.assertIn(skipped, module['sources'][0]['skip'])

    def test_launcher_sets_pythonpath_and_runs_module(self):
        text = (ROOT / 'flatpak' / 'launcher.sh').read_text(encoding='utf-8')
        self.assertIn('PYTHONPATH=/app/share', text)
        self.assertIn('python3 -m cleanix.main', text)

    def test_generated_desktop_is_valid(self):
        generated = ROOT / 'flatpak' / 'make-desktop.sh'
        self.assertTrue(generated.exists())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / f'{APP_ID}.desktop'
            subprocess.run(
                ['bash', str(generated),
                 str(ROOT / 'data' / 'br.cleanix.Cleanix.desktop'), str(out)],
                check=True)
            text = out.read_text(encoding='utf-8')
            self.assertNotIn('@PROJECT_DIR@', text)
            self.assertIn('Exec=cleanix', text)
            self.assertNotIn('\nPath=', text)
            if shutil.which('desktop-file-validate'):
                result = subprocess.run(
                    ['desktop-file-validate', str(out)],
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
