import unittest
import sonar.utils.file
import tests.utils as utils


class TestLoaders(unittest.TestCase):

    file_name = "test.csv"

    def setUp(self):
        super().setUp()
        self.file_path=f"{utils.DIR}/data/{self.file_name}"
        self.loader = sonar.utils.file.load_csv
        self.loaded = self.loader(self.file_path)
    
    def test_load_csv(self):
        self.assertIsNotNone(self.loaded)
        self.assertEqual(self.loaded[0]['name'], 'foo')
        self.assertEqual(self.loaded[1]['name'], 'bar')
        self.assertEqual(self.loaded[0]['desc'], 'bar')
        self.assertEqual(self.loaded[1]['desc'], 'baz')
