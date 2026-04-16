import unittest
import io
import contextlib
import os
from sonar.data import file
from sonar.cli.nemo.parsers import nemo_scan
import tests.utils as test_utils


class TestNemoScan(unittest.TestCase):

    def setUp(self):
        return super().setUp()

    def test_scan_patterns_exists(self):
        file_name = 'scan_patterns.json'
        data_path = file(file_name)
        self.assertTrue(os.path.exists(data_path))

    def test_scan_patterns(self):
        self.assertIsNotNone(nemo_scan.PATTERNS)

    def test_scan_subparser(self):
        subparser = nemo_scan.scan

    def test_scan_func_no_args_does_not_error(self):
        test_utils.redirect_stdout(func=nemo_scan.scan_func, args=None)
            
        