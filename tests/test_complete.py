import io
import runpy
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch


ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT / 'ddgr'))


def fake_response(payload):
    response = MagicMock()
    response.__enter__.return_value.read.return_value = payload
    response.__exit__.return_value = False
    return response


class CompleterTests(unittest.TestCase):
    def test_fetch_completions_parses_response(self):
        # Regression test: the JSON payload is a list, which cannot be
        # used as a context manager; only the HTTP response can.
        payload = b'[{"phrase": "barry norman"}, {"phrase": "barry norris"}]'
        with patch.object(module['urllib'].request, 'urlopen',
                          return_value=fake_response(payload)) as urlopen:
            completions = module['completer_fetch_completions']('barry nor')
        self.assertEqual(completions, ['barry norman', 'barry norris'])
        self.assertIn('q=barry%20nor', urlopen.call_args.args[0])

    def run_completer(self, prefix, urlopen):
        stdout = io.StringIO()
        with patch.object(module['urllib'].request, 'urlopen', urlopen), \
             patch.object(sys, 'stdout', stdout):
            with self.assertRaises(SystemExit) as error:
                module['completer_run'](prefix)
        self.assertEqual(error.exception.code, 0)
        return stdout.getvalue()

    def test_run_prints_completions(self):
        payload = b'[{"phrase": "barry norman"}]'
        output = self.run_completer(
            'barry nor', MagicMock(return_value=fake_response(payload)))
        self.assertEqual(output, 'barry norman\n')

    def test_run_is_quiet_when_request_fails(self):
        urlopen = MagicMock(side_effect=urllib.error.URLError('down'))
        self.assertEqual(self.run_completer('barry nor', urlopen), '')

    def test_run_is_quiet_when_response_is_malformed(self):
        urlopen = MagicMock(return_value=fake_response(b'not json'))
        self.assertEqual(self.run_completer('barry nor', urlopen), '')

    def test_run_without_prefix_does_not_request(self):
        urlopen = MagicMock(side_effect=AssertionError('urlopen was called'))
        self.assertEqual(self.run_completer('', urlopen), '')


class ReleaseVersionTests(unittest.TestCase):
    def test_version_is_2_3(self):
        self.assertEqual(module['_VERSION_'], '2.3')

    def test_man_page_and_changelog_match_version(self):
        self.assertIn('"Version 2.3"', (ROOT / 'ddgr.1').read_text())
        self.assertTrue((ROOT / 'CHANGELOG').read_text().startswith('ddgr v2.3\n'))


if __name__ == '__main__':
    unittest.main()
