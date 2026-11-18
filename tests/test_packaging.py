import shutil
import subprocess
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
        self.assertEqual(releases[0].get('date'), '2026-11-17')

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
