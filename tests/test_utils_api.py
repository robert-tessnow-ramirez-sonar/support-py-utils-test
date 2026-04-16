import unittest
import sonar.utils.api


class TestApiConfig(unittest.TestCase):

    def setUp(self):
        return super().setUp()
    
    def test_config_init(self):
        self.assertIsNotNone(sonar.utils.api.Config())

    def test_api_config_init(self):
        self.assertIsNotNone(sonar.utils.api.ApiConfig())


class TestApiJira(unittest.TestCase):

    def setUp(self):
        return super().setUp()
    
    def test_jira_wrapper_init(self):
        self.assertIsNotNone(sonar.utils.api.JiraWrapper())


class TestApiZendesk(unittest.TestCase):

    def setUp(self):
        return super().setUp()
    
    def test_zendesk_wrapper_init(self):
        self.assertIsNotNone(sonar.utils.api.ZendeskWrapper())