import unittest
import io
import contextlib
import os
from sonar.data import file
from sonar.cli.nemo.parsers import nemo, nemo_dl
import tests.utils as test_utils


class TestNemoDl(unittest.TestCase):

    def setUp(self):
        self.args_input = ['1234']
        self.args_parsed = nemo_dl.dl.parse_args(self.args_input)
        return super().setUp()

    def test_nemo_dl_parses_ticket_number(self):
        self.assertEqual(self.args_parsed.params[0], self.args_input[0])
        self.assertEqual(self.args_parsed.verbose,0)

    def test_nemo_dl_default_type_is_tickets(self):
        self.assertEqual(self.args_parsed.type, 'tickets')

    def test_nemo_dl_default_dir_is_cwd(self):
        self.assertEqual(self.args_parsed.dir, './')

    def test_nemo_dl_default_flat_is_false(self):
        self.assertFalse(self.args_parsed.flat)

    def test_nemo_dl_default_regex_is_dot_glob(self):
        self.assertEqual(self.args_parsed.regex, '.*')

    def test_nemo_dl_default_env_not_none(self):
        self.assertIn('/.nemo/.env', self.args_parsed.env)

    def test_nemo_dl_default_verbose_zero(self):
        self.assertEqual(self.args_parsed.verbose,0)
