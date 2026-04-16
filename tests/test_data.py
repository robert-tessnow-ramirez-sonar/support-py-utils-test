import unittest
from sonar.data import file


class TestData(unittest.TestCase):

    def setUp(self):
        return super().setUp()
    
    def test_data_file_returns_path_to_data_file(self):
        some_file = 'some_file.json'
        data_path = file('some_file.json')
        self.assertIn(f'sonar/data/{some_file}',  data_path)