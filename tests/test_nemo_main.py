import unittest
import sys
import io
import contextlib
from argparse import Namespace

from sonar.cli.nemo.main import main as nemo
from sonar.cli.nemo.main import setup as setup
from sonar.cli.nemo.utils import redact_args_for_logging


class TestMain(unittest.TestCase):

    def setUp(self):
        sys.argv = [sys.argv[0]]
        return super().setUp()
    
    def redirect_stdout(self, args:list=None):
        """redirects stdout to keep test output clean"""
        with contextlib.redirect_stdout(io.StringIO()) as buffer:
            nemo(args)

    def redirect_stdout_sys_exit(self, args:list=None):
        """redirect stdout and handle argparse exit codes"""
        with contextlib.redirect_stdout(io.StringIO()) as buffer:
            with self.assertRaises(SystemExit):
                nemo(args)

    def test_nemo_no_args(self):
        self.redirect_stdout()

    def test_nemo_help(self):
        self.redirect_stdout_sys_exit(['--help'])

    def test_nemo_token_help(self):
        self.redirect_stdout_sys_exit(['token', '--help'])

    def test_nemo_env_help(self):
        self.redirect_stdout_sys_exit(['env', '--help'])

    def test_nemo_certifi(self):
        self.redirect_stdout(['certifi'])

    def test_nemo_certifi_help(self):
        self.redirect_stdout_sys_exit(['certifi', '--help'])

    def test_nemo_dl(self):
        self.redirect_stdout_sys_exit(['dl'])

    def test_nemo_dockersq(self):
        self.redirect_stdout(['dockersq'])

    def test_nemo_run_ls(self):
        self.redirect_stdout(['run', 'ls'])

    def test_nemo_rg_help(self):
        self.redirect_stdout_sys_exit(['rg', '++help'])

    def test_nemo_scan(self):
        self.redirect_stdout(['scan'])

class TestSetup(unittest.TestCase):

    def setUp(self):
        return super().setUp()
    
    def test_setup(self):
        setup(args=None)


class TestRedactArgsForLogging(unittest.TestCase):

    def test_redacts_sensitive_dockersq_args(self):
        # Dummy values for redaction test only (not real credentials).
        _jf = 'jfrog-test-dummy'
        _kc = 'kc-admin-test-dummy'
        args = Namespace(jfrog_token=_jf, tag='enterprise')
        setattr(args, 'keycloak_admin_password', _kc)
        s = redact_args_for_logging(args)
        self.assertNotIn(_jf, s)
        self.assertNotIn(_kc, s)
        self.assertIn('***REDACTED***', s)
        self.assertIn('enterprise', s)
