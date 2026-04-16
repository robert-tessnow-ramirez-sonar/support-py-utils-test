import unittest
import tests.utils as utils
from sonar.scripts.zendesk_migration.utils import build_ticket_from_jira_issue_for_import as build_ticket
from sonar.scripts.zendesk_migration.utils import UserNotInZendeskException


class TestBuildTicketCase(unittest.TestCase):

    def setUp(self):
        self.users_emails_ids = utils.load_data("users_emails_ids.json")
        self.team_emails_ids = utils.load_data("team_emails_ids.json")
        self.issue_file = "deactivated_assignee_issue.json"
        self.ticket_file = "deactivated_assignee_ticket.json"
        self.default_assignee = "austin.smith@sonarsource.com"

    def test_build_ticket(self):
        issue = utils.load_data(self.issue_file)
        actual_ticket = utils.load_data(self.ticket_file)['ticket']
        built_ticket = build_ticket(issue, self.users_emails_ids, self.team_emails_ids)
        self.assertEqual(built_ticket['requester_id'], actual_ticket['requester_id'])
        self.assertEqual(built_ticket['assignee_id'], self.team_emails_ids[self.default_assignee])
        self.assertEqual(built_ticket['subject'], actual_ticket['subject'])
        self.assertEqual(built_ticket['status'], actual_ticket['status'])
        self.assertEqual(built_ticket['custom_status_id'], actual_ticket['custom_status_id'])
        self.assertEqual(built_ticket['tags'], actual_ticket['tags'])
        self.assertEqual(built_ticket['external_id'], actual_ticket['external_id'])
        built_cfs = {cf['id']:cf['value'] for cf in built_ticket['custom_fields']}
        actual_cfs = {cf['id']:cf['value'] for cf in actual_ticket['custom_fields']}
        for k,v in built_cfs.items():
            self.assertEqual(v, actual_cfs[k], f"{k}:{v} - {actual_cfs[k]}")


class TestAssigneeNotInZendesk(TestBuildTicketCase):

    def setUp(self):
        super().setUp()
        self.issue_file = "deactivated_assignee_issue.json"
        self.ticket_file = "deactivated_assignee_ticket.json"


class TestNullAssignee(TestBuildTicketCase):

    def setUp(self):
        super().setUp()
        self.issue_file = "no_assignee_issue.json"
        self.ticket_file = "no_assignee_ticket.json"


class TestUserNotInZendeskRaisesException(TestBuildTicketCase):

    def setUp(self):
        super().setUp()
        self.issue_file = "reporter_not_in_zd_issue.json"
        self.ticket_file = "reporter_not_in_zd_ticket.json"

    def test_build_ticket(self):
        issue = utils.load_data(self.issue_file)
        with self.assertRaises(UserNotInZendeskException):
            build_ticket(issue, self.users_emails_ids, self.team_emails_ids)